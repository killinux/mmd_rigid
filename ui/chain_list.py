"""UIList for displaying detected bone chains."""

import bpy


class MMD_UL_ChainList(bpy.types.UIList):
    bl_idname = "MMD_UL_ChainList"

    def draw_item(self, context, layout, data, item, icon, active_data, active_property, index):
        if self.layout_type in {'DEFAULT', 'COMPACT'}:
            row = layout.row(align=True)
            row.prop(item, "enabled", text="")
            row.label(text=item.name)

            type_icons = {
                'HAIR': 'PARTICLEMODE',
                'SKIRT': 'MOD_CLOTH',
                'BUST': 'MESH_UVSPHERE',
                'ACCESSORY': 'LINKED',
            }
            icon_name = type_icons.get(item.chain_type, 'OBJECT_DATA')
            row.label(text="", icon=icon_name)
            row.prop(item, "preset", text="")

        elif self.layout_type == 'GRID':
            layout.alignment = 'CENTER'
            layout.label(text=item.name)


classes = [MMD_UL_ChainList]
