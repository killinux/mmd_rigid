"""mmd_tools compatibility layer - detect and import mmd_tools regardless of fork."""

_mmd_tools = None
_model_class = None


def get_mmd_tools():
    global _mmd_tools
    if _mmd_tools is not None:
        return _mmd_tools

    try:
        import mmd_tools
        _mmd_tools = mmd_tools
        return _mmd_tools
    except ImportError:
        pass

    try:
        import mmd_tools_local as mmd_tools
        _mmd_tools = mmd_tools
        return _mmd_tools
    except ImportError:
        pass

    return None


def get_model_class():
    global _model_class
    if _model_class is not None:
        return _model_class

    mmd = get_mmd_tools()
    if mmd is None:
        return None

    try:
        from mmd_tools.core.model import Model
        _model_class = Model
    except ImportError:
        try:
            from mmd_tools_local.core.model import Model
            _model_class = Model
        except ImportError:
            return None

    return _model_class


def find_mmd_root(obj):
    """Walk up the hierarchy to find the MMD root object."""
    if obj is None:
        return None
    current = obj
    while current:
        if getattr(current, 'mmd_type', None) == 'ROOT':
            return current
        current = current.parent
    return None


def get_armature(root_obj):
    """Get the armature object from an MMD root."""
    for child in root_obj.children:
        if child.type == 'ARMATURE':
            return child
    return None


def is_mmd_tools_available():
    return get_mmd_tools() is not None
