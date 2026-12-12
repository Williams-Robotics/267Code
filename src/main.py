# ---------------------------------------------------------------------------- #
#                                                                              #
# 	Module:       main.py                                                      #
# 	Author:       Vincent                                                        #
# 	Created:      10/31/2026, 11:23:48 AM                                       #
# 	Description:  V5 project                                                   #
#                                                                              #
# ---------------------------------------------------------------------------- #
"""
Controls:

Left Stick:Forwards and Back
Right Stick: Rotation

Down DPAD: Toggle Reverse Driving(flip which way is forward, useful for grabbing vs scoring)
A:Toggle Tounge
B: Toggle Wing
X: Toggle Butt(Big Robot Only)
Y: Hold to enable strafing with left stick
"""

# Library imports
from vex import *

# Brain should be defined by default
brain = Brain()
controller = Controller(PRIMARY)
import math

# endregion
# region  MOTOR & PNEUMATICS CONFIGURATION
# Configure your motor ports here
FRONT_LEFT_PORT = Ports.PORT10
FRONT_RIGHT_PORT = Ports.PORT12
BACK_LEFT1_PORT = Ports.PORT9
BACK_LEFT2_PORT = Ports.PORT8
BACK_RIGHT1_PORT = Ports.PORT19
BACK_RIGHT2_PORT = Ports.PORT18


# Configure motor reverse settings (True = reversed, False = normal)
FRONT_LEFT_REVERSE = True
FRONT_RIGHT_REVERSE = False
BACK_LEFT1_REVERSE = True
BACK_LEFT2_REVERSE = True
BACK_RIGHT1_REVERSE = False
BACK_RIGHT2_REVERSE = False

# endregion
# region  SENSOR CONFIG
AI_PORT = Ports.PORT7
INT_PORT = Ports.PORT21
# endregion
# region  DRIVE INIT
# Initialize motors with configured ports and reverse settings
front_left = Motor(FRONT_LEFT_PORT, GearSetting.RATIO_6_1, FRONT_LEFT_REVERSE)
front_right = Motor(FRONT_RIGHT_PORT, GearSetting.RATIO_6_1, FRONT_RIGHT_REVERSE)
back_left1 = Motor(BACK_LEFT1_PORT, GearSetting.RATIO_6_1, BACK_LEFT1_REVERSE)
back_left2 = Motor(BACK_LEFT2_PORT, GearSetting.RATIO_6_1, BACK_LEFT2_REVERSE)
back_right1 = Motor(BACK_RIGHT1_PORT, GearSetting.RATIO_6_1, BACK_RIGHT1_REVERSE)
back_right2 = Motor(BACK_RIGHT2_PORT, GearSetting.RATIO_6_1, BACK_RIGHT2_REVERSE)
# endregion
# region  INTAKE FUNCS
back_left = MotorGroup(back_left1, back_left2)
back_right = MotorGroup(back_right1, back_right2)


def drive():
    forward = controller.axis3.position()  # Left stick Y-axis
    turn_val = controller.axis1.position()
    if forward == 0 and turn_val == 0:
        stop_drive()
    if abs(turn_val) < 10:
        turn = 2 * abs(turn_val)
    elif abs(turn_val) < 60:
        turn = 0.006 * ((abs(turn_val) - 10) ** 2) + 20
    else:
        turn = 40 + (
            (60 / (math.exp(2) - 1)) * (math.exp(0.05 * (abs(turn_val) - 60)) - 1)
        )
    if turn_val < 0:
        turn *= -1

    front_left_speed = forward + turn
    front_right_speed = forward - turn
    back_left_speed = forward + turn
    back_right_speed = forward - turn

    # Set motor velocities
    front_left.spin(FORWARD, front_left_speed, PERCENT)
    front_right.spin(FORWARD, front_right_speed, PERCENT)
    back_left.spin(FORWARD, back_left_speed, PERCENT)
    back_right.spin(FORWARD, back_right_speed, PERCENT)


# endregion'

# region  SENSOR INIT

# AI Classification Competition Element IDs - Push Back
# class GameElementsPushBack:
#     BLUE_BLOCK = 0
#     RED_BLOCK = 1
# # AI Vision Color Descriptions
# ai__BBLUE = Colordesc(1, 32, 154, 226, 10, 0.2)
# ai__BRED = Colordesc(2, 231, 42, 92, 10, 0.2)


# Initialize motors with configured ports and reverse settings
# front_left = Motor(FRONT_LEFT_PORT, GearSetting.RATIO_18_1, FRONT_LEFT_REVERSE)

ai = AiVision(AI_PORT, AiVision.ALL_AIOBJS, AiVision.ALL_TAGS)
imu = Inertial(INT_PORT)
timer = Timer()
FOCAL_LEN = 320 / 2 * (math.tan(math.radians(74 / 2)))
TAG_SIZE_MM = 17
# endregion


# region DRIVETRAIN FUNCS
def ai_stuff():
    controller.screen.clear_screen()
    controller.screen.set_cursor(1, 1)
    obj = ai.take_snapshot(AiVision.ALL_AIOBJS)
    sum = [0, 0, 0, 0, 0]
    tag_num = -1
    tag_ang = -1
    for item in obj:
        # controller.screen.print("ID: {}, Score: {}; X: {}, Y: {}".format(item.id,item.score,item.centerX, item.centerY))
        sum[item.id] += 1
        # controller.screen.next_row()
    tags = ai.take_snapshot(AiVision.ALL_TAGS)
    if tags[0].exists:
        tag_num = tags[0].id
        tag_ang = tags[0].angle
        if gotag:
            goto_tag(tags[0])
    controller.screen.print("Cups: {} | Yellow: {}".format(sum[4], sum[3]))
    controller.screen.next_row()
    controller.screen.print("RY: {} | BY: {}".format(sum[2], sum[1]))
    controller.screen.next_row()
    controller.screen.print("RB: {} | Tag: {}".format(sum[0], tag_num))
    # controller.screen.print("Saw {} Objects".format((sum)))


def goto_tag(tag):
    brain.screen.print("Going to tag ID:", tag.id)
    # rotate_to(imu.heading() + wrap_angle(tag.angle))
    x = tag.centerX
    cam_angle = (74 / 320) * (x - 160)  # Angle to tag from camera
    dist = (TAG_SIZE_MM * FOCAL_LEN) / tag.width  # distance to tag in mm
    offset = (38.5 / 2) + 0.5  # Offset from camera to center in mm

    tag_forward = (
        dist * math.cos(math.radians(cam_angle)) + offset
    )  # forward distnace to tag, from bot center
    tag_right = dist * math.sin(
        math.radians(cam_angle)
    )  # Horizontal distance to tag, from bot center

    true_angle_deg = math.degrees(
        math.atan2(tag_right, tag_forward)
    )  # Angle offset from center of bot
    target_heading = wrap_angle(imu.heading() + true_angle_deg)
    rotate_to(target_heading)


def wrap_error(target, current):
    # Returns shortest angular distance in the range [-180, 180]
    return (target - current + 180) % 360 - 180


def rotate_to(heading):
    Kp, Ki, Kd = 0.25, 0.03, 0

    # Calculate initial wrapped error (target - current)
    error = wrap_angle(heading - imu.heading())
    prev_error = error
    total_error = 0
    settled_loops = 0

    while True:
        controller.screen.clear_screen()
        controller.screen.set_cursor(1, 1)
        controller.screen.print("Angle: {}".format(imu.heading()))
        controller.screen.next_row()
        controller.screen.print("Goal: {} ".format(heading))
        error = wrap_angle(heading - imu.heading())
        if abs(error) > 15:
            total_error = 0
        rotate_speed, prev_error, total_error = PID(
            error, 0, Kp, Ki, Kd, prev_error, total_error
        )
        rotate_speed = max(-33, min(33, rotate_speed))

        front_left.spin(FORWARD, rotate_speed, PERCENT)
        front_right.spin(FORWARD, -rotate_speed, PERCENT)
        back_left.spin(FORWARD, rotate_speed, PERCENT)
        back_right.spin(FORWARD, -rotate_speed, PERCENT)

        if abs(error) <= 0.5:
            break
        #     settled_loops += 1
        #     if settled_loops >= 5:
        #         break
        # else:
        #     settled_loops = 0
        wait(20, MSEC)
    stop_drive()


def stop_drive():
    """Stop all drive motors."""
    front_left.stop(HOLD)
    front_right.stop(HOLD)
    back_left.stop(HOLD)
    back_right.stop(HOLD)


def wrap_angle(a):
    if a > 180:
        a -= 360
    if a < -180:
        a += 360
    return a


# region SENSOR FUNCS


def PID(desired_state, current_state, Kp, Ki, Kd, prev_error, total_error):
    # Blank PID Function, so we can use it everywhere
    """
    ### PID Function

    desired_state-- What we want

    current_state-- where we are

    Kp,Ki,Kd: Tuning variables

    Prev_error: previous error

    total_error: total error
    """

    """## Desired position (adjust number based on what we need the robot to do)
    desired_state = 0

    ## Variables used in PID algo (adjust numbers based on what we need the robot to do)
    Kp = 0
    Ki = 0
    Kd = 0
    ## Remember to test each constants one at a time, this affects output of PID controller

    Ki_total = 0 # sum from integral
    prev_error = 0

    while True():"""
    ## get error
    error = desired_state - current_state
    ## Kp : proportional correction
    proportional = Kp * error
    ## Ki : integral correction
    total_error += error  ## add current error to summation
    integral = Ki * total_error  ## get Ki Result by applying tuning constant to total
    ## consider limits on Ki perchance?
    ## Kd : derivative
    derivative = Kd * (error - prev_error)
    prev_error = error
    ## sum P, I, and D
    PID_result = proportional + integral + derivative
    return PID_result, prev_error, total_error
    ## apply PID_result (sum) to the bot depending on which component we want it to adjust


def initialize():
    imu.calibrate
    imu.set_heading(0)
    wait(1500, MSEC)
    while imu.is_calibrating():
        wait(50, MSEC)
    imu.set_heading(0, DEGREES)
    imu.set_rotation(0, DEGREES)


# other funcs here
# endregion
# region  MAIN PROGRAM
initialize()

brain.screen.print("X-Drive Ready")
brain.screen.new_line()
brain.screen.print("Use controller to drive")


def user_control():
    # COMMENT OUT FOR THE ACTUAL
    global gotag
    while True:
        controller.screen.clear_screen()
        if controller.buttonY.pressing():
            gotag = True
        else:
            gotag = False
        ai_stuff()
        drive()
        wait(10, MSEC)


# endregion

# create competition instance
# comp = Competition(user_control, autonomous_v2_blue)

# actions to do when the program starts
brain.screen.clear_screen()
user_control()
# autonomous()
