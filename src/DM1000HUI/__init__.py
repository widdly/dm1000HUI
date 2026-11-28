from .DM1000HUI import DM1000HUI


def create_instance(c_instance):
    return DM1000HUI(c_instance, 0)
