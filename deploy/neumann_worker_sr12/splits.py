def guard(*a, **k):
    raise PermissionError('closed discovery boundary: no family lists in the worker')
def split(*a, **k):
    raise PermissionError('closed discovery boundary')
