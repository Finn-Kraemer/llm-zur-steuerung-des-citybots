"""
CmdVel Subscriber Node
Autor: Finn Krämer
Beschreibung: Lauscht auf /cmd_vel und loggt lineare und Winkelgeschwindigkeit. Die Node diente zum Testen des Codes.
"""

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist

# Node für /cmd_vel
class CmdVelSubscriber(Node):
    def __init__(self):
        super().__init__('cmd_vel_subscriber')
        # Subscription auf Topic
        self.subscription = self.create_subscription(
            Twist,
            '/cmd_vel',
            self.listener_callback,
            10)
        self.get_logger().info('Höre auf /cmd_vel...')

    # Callback bei eingehender Nachricht
    def listener_callback(self, msg):
        linear_x = msg.linear.x
        angular_z = msg.angular.z
        self.get_logger().info(
            f'Nachricht erhalten -> Lineare Geschwindigkeit (x): {linear_x:.2f}, '
            f'Winkelgeschwindigkeit (z): {angular_z:.2f}'
        )

def main(args=None):
    rclpy.init(args=args)
    node = CmdVelSubscriber()
    try:
        # Node aktiv halten
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        # Aufräumen
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()
