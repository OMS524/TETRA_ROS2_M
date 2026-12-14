#!/usr/bin/env python3
"""Check the installed DS4 model, mesh bounds and navigation collision areas."""
import ast
import hashlib
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET

import numpy as np
import yaml
from ament_index_python.packages import get_package_share_directory
from scipy.spatial.transform import Rotation


def origin_transform(origin):
    transform = np.eye(4)
    if origin is not None:
        rpy = np.fromstring(origin.get('rpy', '0 0 0'), sep=' ')
        transform[:3, :3] = Rotation.from_euler('xyz', rpy).as_matrix()
        transform[:3, 3] = np.fromstring(origin.get('xyz', '0 0 0'), sep=' ')
    return transform


def horizontal_faces_at(points, xy):
    """Return heights of horizontal STL faces covering the given XY point."""
    triangles = points.reshape(-1, 3, 3)
    flat = triangles[np.ptp(triangles[:, :, 2], axis=1) < 1e-9]
    a, b, c = (flat[:, i, :2] for i in range(3))
    # Signed edge tests work for both windings. Skip faces with a degenerate XY projection.
    area = np.cross(b - a, c - a)
    edges = np.stack([np.cross(b - a, xy - a), np.cross(c - b, xy - b),
                      np.cross(a - c, xy - c)], axis=1)
    inside = (edges >= -1e-12).all(axis=1) | (edges <= 1e-12).all(axis=1)
    return flat[inside & (np.abs(area) > 1e-12), 0, 2]


def main():
    description = Path(get_package_share_directory('tetra_description'))
    nav = Path(get_package_share_directory('tetra_navigation2'))
    model = ET.fromstring(subprocess.check_output(['xacro', str(description / 'urdf/tetra.xacro')]))
    links = {link.attrib['name']: link for link in model.findall('link')}
    assert {'base_link', 'base_footprint', 'base_Upperlink',
            'l_rear_caster_wheel', 'r_rear_caster_wheel'} <= links.keys()
    parents = {joint.find('child').attrib['link']: joint for joint in model.findall('joint')}

    def link_pose(link):
        if link == 'base_footprint':
            return np.eye(4)
        joint = parents[link]
        assert joint.attrib['type'] == 'fixed'
        return link_pose(joint.find('parent').attrib['link']) @ origin_transform(joint.find('origin'))

    mesh_dir = description / 'meshes/ds4_m'
    for line in (mesh_dir / 'SHA256SUMS').read_text().splitlines():
        digest, filename = line.split()
        assert hashlib.sha256((mesh_dir / filename).read_bytes()).hexdigest() == digest
    bounds = []
    mesh_links = []
    deck_faces = []
    bracket_bottom = None
    for name, link in links.items():
        for visual in link.findall('visual'):
            mesh = visual.find('geometry/mesh')
            if mesh is None:
                continue
            uri = mesh.attrib['filename']
            prefix = 'package://tetra_description/'
            if name == 'camera_bracket_link':
                assert uri == prefix + 'meshes/cambrk_assy_45.STL'
            else:
                assert uri.startswith(prefix + 'meshes/ds4_m/'), f'Non-DS4 asset loaded: {uri}'
            data = (description / uri[len(prefix):]).read_bytes()
            triangles = np.frombuffer(data[84:], dtype=np.dtype([
                ('normal', '<f4', (3,)), ('vertices', '<f4', (3, 3)), ('attribute', '<u2')]))
            scale = np.fromstring(mesh.attrib['scale'], sep=' ')
            pose = link_pose(name) @ origin_transform(visual.find('origin'))
            points = (triangles['vertices'].reshape(-1, 3) * scale) @ pose[:3, :3].T + pose[:3, 3]
            if name in ('base_link', 'base_Upperlink'):
                deck_faces.extend(horizontal_faces_at(points, np.array([0.10855, 0])))
            if name == 'camera_bracket_link':
                bracket_bottom = points[:, 2].min()
                # Measure each hole rim on the installed underside around its deck bolt axis.
                underside = points[np.abs(points[:, 2] - bracket_bottom) < 1e-7, :2]
                for bolt_y, span_y in [(-0.0496, 0.0055), (0.0496, 0.0155)]:
                    bolt = (link_pose('base_link') @ [0.10855, bolt_y, 0.236, 1])[:2]
                    rim = underside[np.linalg.norm(underside - bolt, axis=1) < 0.009]
                    assert len(rim), f'Missing mounting hole at {bolt}'
                    low, high = rim.min(axis=0), rim.max(axis=0)
                    assert np.allclose(high - low, [0.0055, span_y], atol=1e-6)
                    offset = (low + high) / 2 - bolt
                    # Center the round hole and allow travel along the straight part of the slot.
                    assert abs(offset[0]) < 1e-6 and abs(offset[1]) <= (span_y - 0.0055) / 2 + 1e-6, offset
            bounds.extend([points.min(axis=0), points.max(axis=0)])
            mesh_links.append(name)
    assert len(mesh_links) == 9 and mesh_links.count('camera_bracket_link') == 1
    assert deck_faces and bracket_bottom is not None and np.isclose(bracket_bottom, max(deck_faces))
    camera = np.linalg.inv(link_pose('base_link')) @ link_pose('camera1_link')
    assert np.allclose(camera[:3, 3], [0.170480, 0.017370, 0.327221])
    assert np.allclose(camera[:3, 0], np.array([1, 0, -1]) / np.sqrt(2))
    print('PASS: camera bracket sits on deck over both holes; camera faces forward and 45 degrees down')
    bounds = np.array(bounds)
    low, high = bounds.min(axis=0), bounds.max(axis=0)
    config = yaml.safe_load((nav / 'params/navigation.yaml').read_text())
    footprints = [np.array(ast.literal_eval(config[key][key]['ros__parameters']['footprint']))
                  for key in ('local_costmap', 'global_costmap')]
    assert np.allclose(footprints[0], footprints[1]), 'Local/global footprints disagree'
    footprint = footprints[0]
    # Bounding rectangles are used here; every mesh must fit the navigation area.
    assert np.all(low[:2] >= footprint.min(axis=0) - 1e-6), (low, footprint)
    assert np.all(high[:2] <= footprint.max(axis=0) + 1e-6), (high, footprint)
    monitor = config['collision_monitor']['ros__parameters']
    previous = footprint
    for name in monitor['polygons']:
        polygon = np.array(monitor[name]['points']).reshape(-1, 2)
        assert np.all(previous.min(axis=0) > polygon.min(axis=0)), name
        assert np.all(previous.max(axis=0) < polygon.max(axis=0)), name
        previous = polygon
    print(f'PASS: DS4 assets and two rear casters; mesh bounds {low[:2]} .. {high[:2]} m')
    print('PASS: matching costmap footprints contain the model; stop/slowdown areas enclose them')


if __name__ == '__main__':
    main()
