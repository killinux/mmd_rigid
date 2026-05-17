bl_info = {
    "name": "MMD Rigid Body Generator",
    "author": "mmd_rigid",
    "version": (1, 0, 0),
    "blender": (3, 0, 0),
    "location": "View3D > Sidebar > MMD Physics",
    "description": "Auto-generate rigid bodies and joints for MMD/PMX models",
    "category": "Physics",
}

import bpy
from . import properties, operators, ui


def register():
    properties.register()
    operators.register()
    ui.register()


def unregister():
    ui.unregister()
    operators.unregister()
    properties.unregister()


if __name__ == "__main__":
    register()
