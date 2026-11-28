# Joystick and ROUTING port. Uses the script in the DM1000HUI folder (install all three folders).
from DM1000HUI.DM1000HUI import DM1000HUI


def create_instance(c_instance):
    return DM1000HUI(c_instance, None)
