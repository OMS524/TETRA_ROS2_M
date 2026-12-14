#include <cmath>
#include <functional>
#include <memory>
#include <stdexcept>
#include <string>
#include <utility>

#include <geometry_msgs/msg/transform_stamped.hpp>
#include <pcl/filters/radius_outlier_removal.h>
#include <pcl/point_types.h>
#include <pcl_conversions/pcl_conversions.h>
#include <rclcpp/rclcpp.hpp>
#include <sensor_msgs/msg/point_cloud2.hpp>
#include <tf2/LinearMath/Matrix3x3.hpp>
#include <tf2_ros/buffer.hpp>
#include <tf2_ros/transform_listener.hpp>

using PointCloud2 = sensor_msgs::msg::PointCloud2;

class DepthObstacleFilter : public rclcpp::Node
{
public:
  DepthObstacleFilter()
  : Node("depth_obstacle_filter"), buffer_(get_clock()), listener_(buffer_, this)
  {
    height_frame_ = declare_parameter<std::string>("height_frame", "odom");
    min_height_ = declare_parameter("min_height", 0.05);
    max_height_ = declare_parameter("max_height", 0.70);
    const double range = declare_parameter("max_range", 1.5);
    const double radius = declare_parameter("radius", 0.02);
    const int neighbors = declare_parameter("min_neighbors", 3);
    if (height_frame_.empty() || !std::isfinite(min_height_) || !std::isfinite(max_height_) ||
      min_height_ > max_height_ || !std::isfinite(range) || range <= 0.0 ||
      !std::isfinite(radius) || radius <= 0.0 || neighbors < 1)
    {
      throw std::invalid_argument("Invalid depth obstacle filter parameters");
    }
    max_range_squared_ = range * range;
    filter_.setRadiusSearch(radius);
    filter_.setMinNeighborsInRadius(neighbors);
    publisher_ = create_publisher<PointCloud2>("points_out", rclcpp::QoS(1));
    subscription_ = create_subscription<PointCloud2>(
      "points_in", rclcpp::SensorDataQoS().keep_last(1),
      std::bind(&DepthObstacleFilter::on_cloud, this, std::placeholders::_1));
  }

private:
  void on_cloud(PointCloud2::ConstSharedPtr msg)
  {
    geometry_msgs::msg::TransformStamped tf;
    try {
      tf = buffer_.lookupTransform(height_frame_, msg->header.frame_id, msg->header.stamp,
          rclcpp::Duration::from_seconds(0.10));
    } catch (const tf2::TransformException & ex) {
      RCLCPP_WARN_THROTTLE(get_logger(), *get_clock(), 5000, "Skipping depth cloud: %s", ex.what());
      return;
    }
    const auto & q = tf.transform.rotation;
    const tf2::Vector3 z_axis = tf2::Matrix3x3(tf2::Quaternion(q.x, q.y, q.z, q.w)).getRow(2);
    pcl::PointCloud<pcl::PointXYZ> cloud, obstacles;
    pcl::fromROSMsg(*msg, cloud);
    auto candidates = pcl::make_shared<pcl::PointCloud<pcl::PointXYZ>>();
    candidates->reserve(cloud.size());
    for (const auto & point : cloud) {
      const double z = tf.transform.translation.z +
        z_axis.x() * point.x + z_axis.y() * point.y + z_axis.z() * point.z;
      const double range_squared = point.x * point.x + point.y * point.y + point.z * point.z;
      if (z >= min_height_ && z <= max_height_ && range_squared < max_range_squared_) {
        candidates->push_back(point);
      }
    }
    if (!candidates->empty()) {
      filter_.setInputCloud(candidates);
      filter_.filter(obstacles);
    }
    PointCloud2 output;
    pcl::toROSMsg(obstacles, output);
    // Nav2 uses the cloud frame to locate the sensor origin when applying the marking range.
    output.header = msg->header;
    publisher_->publish(std::move(output));
  }

  tf2_ros::Buffer buffer_;
  tf2_ros::TransformListener listener_;
  std::string height_frame_;
  double min_height_, max_height_, max_range_squared_;
  pcl::RadiusOutlierRemoval<pcl::PointXYZ> filter_;
  rclcpp::Publisher<PointCloud2>::SharedPtr publisher_;
  rclcpp::Subscription<PointCloud2>::SharedPtr subscription_;
};

int main(int argc, char ** argv)
{
  rclcpp::init(argc, argv);
  rclcpp::spin(std::make_shared<DepthObstacleFilter>());
  rclcpp::shutdown();
  return 0;
}
