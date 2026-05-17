from . import detect_chains, generate_physics, clear_physics

classes = (
    detect_chains.classes +
    generate_physics.classes +
    clear_physics.classes
)


def register():
    import bpy
    for cls in classes:
        bpy.utils.register_class(cls)


def unregister():
    import bpy
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
