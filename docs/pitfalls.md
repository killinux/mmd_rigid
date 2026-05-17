# MMD Blender 插件开发踩坑记录

开发 mmd_rigid（自动刚体生成插件）过程中遇到的问题和解决方案，供后续开发者参考。

---

## 1. mmd_tools 刚体旋转模式是 YXZ，不是 XYZ

### 问题

生成的胶囊体方向与骨骼方向不一致，存在约 8° 偏差。用 `to_euler('XYZ')` 计算出的欧拉角在数学上是正确的，但在 Blender 中显示时方向偏了。

### 原因

mmd_tools 创建的刚体对象 `rotation_mode` 是 `'YXZ'`，而非 Blender 默认的 `'XYZ'`。当你用 `'XYZ'` 顺序计算欧拉角，赋值给一个 `'YXZ'` 模式的对象时，Blender 会按 `'YXZ'` 顺序解释这些角度，导致旋转结果不同。

### 解决

```python
# 错误：与 mmd_tools 的 rotation_mode 不匹配
rot_euler = rot_mat.to_euler('XYZ')

# 正确：匹配 mmd_tools 的 YXZ 旋转模式
rot_euler = rot_mat.to_euler('YXZ')
```

### 排查方法

```python
# 检查刚体对象的实际旋转模式
rb = model.createRigidBody(...)
print(rb.rotation_mode)  # 输出 'YXZ'
```

---

## 2. Blender 胶囊体长轴是 Z 轴，不是 Y 轴

### 问题

初版代码用 `bone_vec.to_track_quat('Y', 'Z')` 把骨骼方向对齐到 Y 轴，结果胶囊体横着放。

### 原因

Blender 的 `rigid_body` 系统中，`CAPSULE` 碰撞形状的长轴沿对象的 **local Z 轴**，而 MMD/PMX 格式中胶囊沿 Y 轴。mmd_tools 在内部做了转换，最终 Blender 中仍然是 Z 轴。

### 解决

构建旋转矩阵时，确保 **local Z 方向对齐骨骼方向**：

```python
# 错误：对齐到 Y 轴
rot = bone_vec.to_track_quat('Y', 'Z').to_euler('YXZ')

# 正确：对齐到 Z 轴（胶囊长轴）
z = bone_vec.normalized()
ref = Vector((0, 0, 1)) if abs(z.dot(Vector((0, 0, 1)))) < 0.9 else Vector((1, 0, 0))
x = ref.cross(z).normalized()
y = z.cross(x).normalized()
rot_mat = Matrix((x, y, z)).transposed().to_3x3()
rot_euler = rot_mat.to_euler('YXZ')
```

---

## 3. to_track_quat 在近垂直向量时有 Gimbal Lock

### 问题

`bone_vec.to_track_quat('Z', 'Y')` 对大部分骨骼有效，但当骨骼接近垂直方向（如几乎沿 -Z 指向的头发骨骼）时，X/Y 分量会出现符号翻转。

### 原因

`to_track_quat(track, up)` 内部用 `up` 向量作为参考来确定旋转。当 track 方向与 up 方向接近平行时，叉积趋近于零，导致数值不稳定。

### 解决

手动构建正交基底，选择一个与骨骼方向尽可能垂直的参考向量：

```python
z = bone_vec.normalized()
# 选择与 z 不平行的参考向量
ref = Vector((0, 0, 1)) if abs(z.dot(Vector((0, 0, 1)))) < 0.9 else Vector((1, 0, 0))
x = ref.cross(z).normalized()
y = z.cross(x).normalized()
rot_mat = Matrix((x, y, z)).transposed().to_3x3()
```

---

## 4. mmd_tools createRigidBody 的参数名是 `name`，不是 `name_j`

### 问题

调用 `model.createRigidBody(name_j=...)` 报错或参数被忽略。

### 原因

mmd_tools 的 `createRigidBody` 和 `createJoint` 方法接收 `**kwargs`，参数名为：
- `name`（不是 `name_j`）
- `name_e`（英文名，可选）
- `bone`（关联骨骼名，字符串）

### 解决

```python
# 错误
model.createRigidBody(name_j="RB_hair_0", ...)

# 正确
model.createRigidBody(name="RB_hair_0", ...)
```

### 排查方法

```python
import inspect
from mmd_tools.core.model import Model
print(inspect.getsource(Model.createRigidBody))
```

---

## 5. createJoint 的参数名是 `rigid_a` / `rigid_b`

### 问题

关节创建时需要传入两个刚体对象。

### 正确用法

```python
model.createJoint(
    name="J_vertical_0",
    location=joint_pos,
    rotation=joint_rot,
    rigid_a=rigid_body_parent,  # 刚体对象，不是索引
    rigid_b=rigid_body_child,
    maximum_location=(0, 0, 0),
    minimum_location=(0, 0, 0),
    maximum_rotation=(ang, ang, ang),
    minimum_rotation=(-ang, -ang, -ang),
    spring_linear=(0, 0, 0),
    spring_angular=(s, s, s),
)
```

注意：`rigid_a` 和 `rigid_b` 传的是 Blender 对象引用，不是索引号或名称字符串。

---

## 6. collision_group_mask 是 16 位布尔列表，True 表示"不碰撞"

### 问题

碰撞组掩码的语义容易搞反。

### 说明

`collision_group_mask` 是长度 16 的布尔列表：
- `True` = **不与该组碰撞**（排除）
- `False` = **与该组碰撞**（包含）

```python
# 自身在 group 1，不与 group 1 碰撞（防自撞），与 group 0（身体）碰撞
mask = [False] * 16
mask[1] = True  # 排除 group 1（自己）
# mask[0] = False → 与 body 碰撞（默认就是 False）
```

---

## 7. 骨骼名匹配需要同时覆盖日文和英文

### 问题

部分 PMX 模型使用英文骨骼名（如 VRoid 导出的模型），纯日文正则匹配会漏掉。

### 典型英文命名

| 日文 | 英文 |
|------|------|
| 髪 | hair / Hair |
| 前髪 | front_hair / FrontHair |
| スカート | skirt / Skirt |
| 胸 | bust / breast / boob |
| リボン | ribbon / Ribbon |

### 解决

同时匹配两种语言：

```python
PHYSICS_PATTERNS = {
    'HAIR': [r'髪', r'hair', r'Hair'],
    'SKIRT': [r'スカート', r'skirt', r'Skirt'],
    'BUST': [r'胸', r'bust', r'breast', r'boob'],
    ...
}
```

---

## 8. 面部骨骼包含 "hair" 等关键词需要过滤

### 问题

模型中有 `head eyebrow`、`head eyelid` 等面部骨骼，如果不过滤，包含 `head` 的可能被误匹配（虽然 `head` 本身不在模式中，但 `head hair left` 这类骨骼与面部骨骼同层级）。更重要的是 `_shadow_`、`_dummy_`、`unused` 前缀的辅助骨骼需要排除。

### 解决

在分类前先过滤：

```python
SKIP_PATTERNS = [
    r'IK', r'eyelid', r'eyeball', r'eyebrow',
    r'tongue', r'lip', r'jaw', r'cheek',
    r'nose', r'mouth', r'nostril',
    r'_shadow_', r'_dummy_', r'unused',
]
```

---

## 9. 远程部署插件后需要清除 sys.modules 才能热重载

### 问题

通过远程执行更新插件文件后，`addon_disable` + `addon_enable` 并不会重新加载模块代码，因为 Python 的模块缓存。

### 解决

```python
import sys
bpy.ops.preferences.addon_disable(module='mmd_rigid')
# 清除所有子模块缓存
for key in [k for k in sys.modules if k.startswith('mmd_rigid')]:
    del sys.modules[key]
bpy.ops.preferences.addon_enable(module='mmd_rigid')
```

---

## 10. mmd_tools 的 Model API 方法速查

通过 `inspect` 在运行时获取真实 API，不要靠猜：

```python
import inspect
from mmd_tools.core.model import Model

# 列出所有相关方法
print([m for m in dir(Model) if 'rigid' in m.lower() or 'joint' in m.lower()])
# → ['buildJoints', 'buildRigids', 'createJoint', 'createJointPool',
#    'createRigidBody', 'createRigidBodyPool', 'jointGroupObject',
#    'joints', 'rigidBodies', 'rigidGroupObject', 'updateRigid']

# 查看具体参数
print(inspect.getsource(Model.createRigidBody))
```

---

## 验证清单

开发 mmd_tools 相关插件时，建议按以下顺序验证：

1. **旋转模式**：`print(rb.rotation_mode)` — 确认是 XYZ 还是 YXZ
2. **胶囊轴向**：`rb.rotation_euler.to_matrix() @ Vector((0,0,1))` — 应与骨骼方向一致
3. **参数签名**：`inspect.getsource(Model.createRigidBody)` — 不要猜参数名
4. **碰撞掩码**：True = 不碰撞，False = 碰撞
5. **骨骼命名**：同时测试日文和英文命名的模型
