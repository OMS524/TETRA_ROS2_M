#include <algorithm>
#include <chrono>
#include <cmath>
#include <memory>
#include <stdexcept>

#include <geometry_msgs/msg/twist.hpp>
#include <rclcpp/rclcpp.hpp>
#include <sensor_msgs/msg/laser_scan.hpp>
#include <sensor_msgs/msg/point_cloud2.hpp>

// Humble Collision Monitor ignores stale sources. Never pass its velocity
// through without fresh lidar AND filtered depth in the camera-dependent profile.
class NavSensorGuard : public rclcpp::Node
{
  using Twist = geometry_msgs::msg::Twist;
  using Scan = sensor_msgs::msg::LaserScan;
  using Cloud = sensor_msgs::msg::PointCloud2;
  using Clock = std::chrono::steady_clock;

public:
  NavSensorGuard()
  : Node("nav_sensor_guard"), timeout_(declare_parameter("sensor_timeout", 0.5))
  {
    if (!std::isfinite(timeout_) || timeout_ <= 0.0) {
      throw std::invalid_argument("sensor_timeout must be positive");
    }
    const auto qos = rclcpp::SensorDataQoS().keep_last(1);
    scan_ = create_subscription<Scan>("scan", qos, [this](Scan::ConstSharedPtr msg) {
        scan_until_ = msg->ranges.empty() ? Clock::time_point{} : deadline(msg->header.stamp);
      });
    // An empty *filtered* cloud is normal when the only visible surface is the floor.
    depth_ = create_subscription<Cloud>("obstacles", qos, [this](Cloud::ConstSharedPtr msg) {
        depth_until_ = deadline(msg->header.stamp);
      });
    output_ = create_publisher<Twist>("cmd_vel_nav2", 1);
    input_ = create_subscription<Twist>("cmd_vel_monitored", 1, [this](Twist::ConstSharedPtr msg) {
        const auto t = Clock::now();
        if (t >= scan_until_ || t >= depth_until_) {
          RCLCPP_WARN_THROTTLE(get_logger(), *get_clock(), 2000,
            "Holding Nav2 velocity at zero: scan=%s, filtered depth=%s",
            t < scan_until_ ? "ok" : "missing/stale",
            t < depth_until_ ? "ok" : "missing/stale");
          output_->publish(Twist{});
          return;
        }
        output_->publish(*msg);
      });
  }

private:
  Clock::time_point deadline(const rclcpp::Time & stamp)
  {
    const double age = (now() - stamp).seconds();
    if (stamp.nanoseconds() <= 0 || age < -0.1 || age >= timeout_) {
      return {};
    }
    const auto remaining = std::chrono::duration<double>(timeout_ - std::max(0.0, age));
    return Clock::now() + std::chrono::duration_cast<Clock::duration>(remaining);
  }

  const double timeout_;
  Clock::time_point scan_until_{}, depth_until_{};
  rclcpp::Subscription<Scan>::SharedPtr scan_;
  rclcpp::Subscription<Cloud>::SharedPtr depth_;
  rclcpp::Subscription<Twist>::SharedPtr input_;
  rclcpp::Publisher<Twist>::SharedPtr output_;
};

int main(int argc, char ** argv)
{
  rclcpp::init(argc, argv);
  rclcpp::spin(std::make_shared<NavSensorGuard>());
  rclcpp::shutdown();
  return 0;
}
