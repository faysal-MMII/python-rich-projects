import sys
from os import *

def BadFunctionName():
    x=1+2
    return x

class myclass:
    def __init__(self):
        pass

def another_function_with_a_very_long_name_that_exceeds_the_recommended_line_length_limit():
    pass

CONSTANT = "value"

def good_function():
    """This function has a docstring"""
    result = 10 + 20
    return result

class GoodClass:
    pass
