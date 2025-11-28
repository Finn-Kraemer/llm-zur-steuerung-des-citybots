/*
 * GoalPose
 * Autor: Pascal Grosch
 * Beschreibung: Sendet einmalig ein NavigateToPose-Ziel an Nav2. 
 * Zielpose kommt aus Node-Parametern (goal_x, goal_y, goal_z, goal_w).
 */

#include "rclcpp/rclcpp.hpp"
#include "nav2_msgs/action/navigate_to_pose.hpp"
#include "rclcpp_action/rclcpp_action.hpp"

class GoalPose : public rclcpp::Node
{
public:
  using NavigateToPose = nav2_msgs::action::NavigateToPose;
  using GoalHandleNavigateToPose = rclcpp_action::ClientGoalHandle<NavigateToPose>;

  GoalPose()
  : Node("goalPose")
  {
    // ---- Parameter mit Defaults (map-Frame Pose: x,y und yaw als Quaternion z,w) ----
    this->declare_parameter<double>("goal_x", 20.579);
    this->declare_parameter<double>("goal_y", 1.721);
    this->declare_parameter<double>("goal_z", -0.748);
    this->declare_parameter<double>("goal_w", 0.664);

    // ---- Action-Client für Nav2 ----
    nav_to_pose_client_ = rclcpp_action::create_client<NavigateToPose>(this, "navigate_to_pose");

    // ---- Timer: warte kurz, dann Ziel senden ----
    timer_ = this->create_wall_timer(
      std::chrono::seconds(2),
      std::bind(&GoalPose::send_goal, this));
  }

private:
  rclcpp_action::Client<NavigateToPose>::SharedPtr nav_to_pose_client_;
  rclcpp::TimerBase::SharedPtr timer_;

  void send_goal()
  {
    // Warte auf Nav2-Server
    if (!nav_to_pose_client_->wait_for_action_server(std::chrono::seconds(5))) {
      RCLCPP_ERROR(this->get_logger(), "Warte auf Navigationsserver fehlgeschlagen.");
      return;
    }

    // Parameter auslesen
    const double x = this->get_parameter("goal_x").as_double();
    const double y = this->get_parameter("goal_y").as_double();
    const double z = this->get_parameter("goal_z").as_double();
    const double w = this->get_parameter("goal_w").as_double();

    // Goal-Nachricht füllen (Frame: map)
    NavigateToPose::Goal goal_msg;
    goal_msg.pose.header.frame_id = "map";
    goal_msg.pose.header.stamp = this->now();
    goal_msg.pose.pose.position.x = x;
    goal_msg.pose.pose.position.y = y;
    goal_msg.pose.pose.orientation.z = z;
    goal_msg.pose.pose.orientation.w = w;

    RCLCPP_INFO(this->get_logger(), "Ziel gesendet: x=%.2f, y=%.2f, z=%.5f, w=%.5f", x, y, z, w);

    // Optionale Callbacks (kurz gehalten)
    rclcpp_action::Client<NavigateToPose>::SendGoalOptions opts;
    opts.goal_response_callback = [this](std::shared_ptr<GoalHandleNavigateToPose> handle) {
      if (!handle) {
        RCLCPP_ERROR(this->get_logger(), "Goal wurde vom Server abgelehnt.");
      } else {
        RCLCPP_INFO(this->get_logger(), "Goal akzeptiert.");
      }
    };
    opts.feedback_callback = [this](
        GoalHandleNavigateToPose::SharedPtr,
        const std::shared_ptr<const NavigateToPose::Feedback> feedback) {
      // Distanz zur Zielposition (nur Info)
      if (feedback) {
        RCLCPP_INFO_THROTTLE(this->get_logger(), *this->get_clock(), 2000,
          "Restdistanz: %.2f m", feedback->distance_remaining);
      }
    };
    opts.result_callback = [this](const GoalHandleNavigateToPose::WrappedResult & res) {
      switch (res.code) {
        case rclcpp_action::ResultCode::SUCCEEDED:
          RCLCPP_INFO(this->get_logger(), "Navigation erfolgreich.");
          break;
        case rclcpp_action::ResultCode::ABORTED:
          RCLCPP_ERROR(this->get_logger(), "Navigation abgebrochen.");
          break;
        case rclcpp_action::ResultCode::CANCELED:
          RCLCPP_WARN(this->get_logger(), "Navigation abgebrochen (cancel).");
          break;
        default:
          RCLCPP_ERROR(this->get_logger(), "Unbekannter Result-Code.");
          break;
      }
      // Node nach Ergebnis beenden
      rclcpp::shutdown();
    };

    // Goal senden (asynchron); Timer stoppen, damit nur einmal gesendet wird
    nav_to_pose_client_->async_send_goal(goal_msg, opts);
    timer_->cancel();
  }
};

int main(int argc, char ** argv)
{
  rclcpp::init(argc, argv);
  rclcpp::spin(std::make_shared<GoalPose>());
  rclcpp::shutdown();
  return 0;
}

/*
Beispieldaten (Quaternion yaw):
Startpunkt Robot1
x: 13.072129249572754
y: 1.0961761474609375
z: 0.02813355499411372
w: 0.9996041732022697

Endpunkt Robot1
x: 20.57923126220703
y: 1.7208309173583984
z: -0.7480292248606784
w: 0.6636657884465137
*/
