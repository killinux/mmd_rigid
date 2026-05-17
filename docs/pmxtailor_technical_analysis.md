# PmxTailor 技术原理分析

## 项目概况

- **仓库**: https://github.com/miu200521358/pmx_tailor
- **作者**: miu200521358（日本）
- **语言**: Python 77.5% + Cython 22.4%（性能关键路径用 Cython 加速）
- **许可证**: MIT
- **最新版本**: v2.01.02（2024年9月）
- **下载量**: 超过 40,000 次
- **定位**: 自动为 PMX 模型生成物理演算设置，特别擅长处理 VRoid Studio 导出的模型

---

## 代码架构

```
pmx_tailor/
├── src/
│   ├── executor.py                        # 主入口，wxPython GUI
│   ├── mmd/
│   │   ├── PmxData.pyx                    # PMX 数据结构（Cython）
│   │   ├── PmxReader.py                   # PMX 二进制解析器
│   │   ├── PmxWriter.py                   # PMX 二进制写入器
│   │   ├── VmdData.pyx                    # VMD 动作数据结构
│   │   ├── VmdReader.py / VmdWriter.py
│   │   └── VpdReader.py
│   ├── module/
│   │   ├── MMath.pyx                      # 数学库（向量/四元数/矩阵）
│   │   ├── MParams.pyx                    # 骨骼链管理（BoneLinks）
│   │   └── MOptions.py                    # 导出选项
│   ├── service/
│   │   └── PmxTailorExportService.py      # 核心算法（9104行）
│   ├── form/
│   │   ├── MainFrame.py                   # 主窗口
│   │   └── panel/
│   │       ├── ParamPanel.py              # 参数面板（4974行）
│   │       ├── ParamAdvancePanel.py       # 高级参数
│   │       └── ParamBonePanel.py          # 骨骼参数
│   └── utils/
│       ├── MBezierUtils.pyx              # 贝塞尔曲线插值
│       └── MServiceUtils.pyx             # IK 计算
└── crumb/                                 # 辅助工具
```

---

## 核心数据结构

### 刚体（RigidBody）

```python
class RigidBody:
    name: str                    # 日文名称
    english_name: str            # 英文名称
    bone_index: int              # 关联骨骼索引
    collision_group: int         # 碰撞组 (0-15)
    no_collision_group: int      # 非碰撞组掩码 (16位)
    shape_type: int              # 0=球体, 1=盒子, 2=胶囊
    shape_size: MVector3D        # 尺寸
    shape_position: MVector3D    # 位置
    shape_rotation: MVector3D    # 旋转（弧度）
    mass: float                  # 质量
    linear_damping: float        # 移动减衰
    angular_damping: float       # 旋转减衰
    restitution: float           # 反弹系数
    friction: float              # 摩擦系数
    mode: int                    # 0=静态, 1=动态, 2=动态+骨骼追随
```

### 关节（Joint）

```python
class Joint:
    joint_type: int                          # 关节类型
    rigidbody_index_a: int                   # 刚体A索引
    rigidbody_index_b: int                   # 刚体B索引
    position: MVector3D                      # 位置
    rotation: MVector3D                      # 旋转
    translation_limit_min: MVector3D         # 移动下限 (XYZ)
    translation_limit_max: MVector3D         # 移动上限 (XYZ)
    rotation_limit_min: MVector3D            # 旋转下限 (XYZ)
    rotation_limit_max: MVector3D            # 旋转上限 (XYZ)
    spring_constant_translation: MVector3D   # 移动弹簧常数
    spring_constant_rotation: MVector3D      # 旋转弹簧常数
```

### 碰撞检测几何体

工具内部实现了三种碰撞形状的检测：

| 类型 | 检测方法 |
|------|----------|
| MSphere（球体） | 距离比较 |
| MBox（OBB 有向包围盒） | 三轴方向向量 + 点积分离轴测试 |
| MCapsule（胶囊体） | 线段投影 + 半径检测 |

---

## 核心算法流程

### 总体执行流程

```
execute()
  ├── clear_physics()              # 清除模型已有的物理设置
  ├── create_physics()             # 核心：生成物理配置
  │   ├── 顶点聚类 → VirtualVertex
  │   ├── 构建顶点映射矩阵 (vertex_map)
  │   ├── 创建骨骼链
  │   ├── 生成刚体
  │   └── 生成关节（四方向）
  └── change_physics_parent()      # 调整物理父级关系
```

### 步骤一：VirtualVertex 顶点聚类

将多个真实顶点聚合为逻辑虚拟顶点，降低物理系统复杂度：

```python
class VirtualVertex:
    real_vertices: list      # 实际顶点集合
    positions: list          # 位置数据
    normals: list            # 法线向量
    indexes: list            # 面索引
    map_bones: dict          # 骨骼分配映射
    map_rigidbodies: dict    # 刚体分配
```

**关键计算**：位置和法线取平均值

```python
position = np.mean(self.positions, axis=0)
normal = np.mean(self.normals, axis=0)
```

### 步骤二：顶点映射矩阵

```python
vertex_map[v_yidx, v_xidx] = (key_y, key_x)
```

将顶点按**垂直深度**和**水平分布**组织成 2D 网格结构。这使得骨骼和刚体能够系统性地沿链条放置。

### 步骤三：刚体尺寸计算

刚体尺寸从根部到末端按锥形递减：

```python
# 核心参数
vertical_bone_density   # 垂直骨骼密度（影响纵向刚体数量）
horizonal_bone_density  # 水平骨骼密度（影响横向刚体数量）
rigidbody_root_thicks   # 根部厚度（默认 0.07）
rigidbody_end_thicks    # 末端厚度（默认 0.3）
coverage_ratio = 1.2    # 覆盖系数
```

**尺寸推算逻辑**：
- 根据相邻骨骼间距离确定刚体长度
- 根据 root_thicks → end_thicks 线性插值确定各级粗细
- 胶囊体半径 = 厚度 × 覆盖系数

### 步骤四：关节生成（四方向系统）

PmxTailor 使用四种方向的关节连接，形成网状约束结构：

| 符号 | 方向 | 用途 | 默认系数 |
|------|------|------|----------|
| ↓ | 垂直向下 | 主骨骼链方向连接 | 2.8 |
| ↑ | 垂直向上 | 反向约束（稳定性） | - |
| → | 水平方向 | 左右运动约束 | 4.2 |
| ／＼ | 对角线 | 交叉支撑（防穿插） | 1.0 |

```python
# 关节生成示例
joint_key, joint = self.build_joint(
    "↓",              # 方向类型
    10,               # 优先级
    bone_y_idx,       # Y轴索引
    a_rigidbody,      # 刚体A
    b_rigidbody,      # 刚体B
    joint_pos,        # 关节位置
    joint_qq,         # 关节旋转四元数
    base_map_idx,     # 基准映射索引
    ...
)
```

**网状结构示意**：

```
  链A   链B   链C
  ○      ○      ○       ← 根部（骨骼追踪 mode=0）
  │ ╲  ╱ │ ╲  ╱ │       ← 对角关节 ／＼
  ○──────○──────○       ← 水平关节 →
  │ ╱  ╲ │ ╱  ╲ │       ← 对角关节 ／＼
  ○      ○      ○       ← 垂直关节 ↓
  │      │      │
  ○      ○      ○       ← 末端（物理演算 mode=1）
```

### 步骤五：贝塞尔曲线参数插值

在骨骼链上平滑过渡物理参数：

- **二分查找法**：15 次迭代内求解参数 t
- **三次贝塞尔**：计算对应 y 值实现非线性渐变
- **De Casteljau 算法**：曲线分割
- **Catmull-Rom → Bezier 转换**：关键帧平滑

这使得参数过渡不是简单的线性递减，而是可以用曲线控制——比如根部快速变硬、中段缓慢过渡、末端加速变软。

### 步骤六：防穿透算法

使用胶囊体碰撞检测防止裙子穿入身体：

```python
parent_capsule = MCapsule(
    MSegment(
        mat * MVector3D(-y_size, 0, 0),
        mat * MVector3D(y_size, 0, 0)
    ),
    parent_rigidbody.shape_size.x()
)
```

当 `horizonal_joint_restruct = True` 时，检测穿透并迭代约束：
- 迭代次数：0~6 次
- 每次约束比例：`ratio = n * 0.05`
- 逐步收紧关节运动范围直到不穿透

---

## 预设系统

### 12 种物理预设模板

| 分类 | 预设名 | 特性 |
|------|--------|------|
| 布料 | 棉布（コットン） | 非常柔软 |
| 布料 | 丝绸（シルク） | 非常柔软，轻飘 |
| 布料 | 羊毛（ウール） | 中等柔软 |
| 布料 | 天鹅绒（ベルベッド） | 中等 |
| 布料 | 皮革（レザー） | 较硬 |
| 布料 | 牛仔（デニム） | 较硬，厚重 |
| 毛发 | 短发（ショート） | 高阻尼 |
| 毛发 | 长发（ロング） | 中阻尼，惯性大 |
| 毛发 | 呆毛（アホ毛） | 弹性高 |
| 胸部 | 小胸（胸小） | 低质量 |
| 胸部 | 大胸（胸大） | 高质量 |
| 通用 | 单一摆动物（単一揺れ物） | 简单链式 |

### 核心参数范围

| 参数 | 范围 | 默认值 | 含义 |
|------|------|--------|------|
| 质量（質量） | 0.01 ~ 10.0 | 1.5 | 刚体质量 |
| 柔软度（柔らかさ） | 0.01 ~ 5.0 | 1.8 | 空气阻力，越大越飘 |
| 张力（張り） | 0.01 ~ 5.0 | 1.5 | 形状保持力，越大越硬 |
| 垂直骨骼密度 | 1 ~ 20 | 2 | 纵向刚体数量 |
| 水平骨骼密度 | 1 ~ 20 | 2 | 横向刚体数量 |

### 刚体物理参数默认值

| 参数 | 默认值 |
|------|--------|
| mass | 0.5 |
| linear_damping | 0.999 |
| angular_damping | 0.999 |
| restitution | 0.0 |
| friction | 0.2 |

---

## 不同部位的处理策略

### 头发

- 主链方向：垂直向下
- 质量推荐：极小（0.01 左右）
- 移动/旋转衰减：0.9999（高衰减防止过度飘动）
- 从根到尖逐渐减轻质量实现自然摆动
- 检测 `is_material_horizonal` 标志区分横向/纵向发片

### 裙子

- 使用水平方向骨骼布局
- 支持褶裙（特殊处理全表面）
- 多层物理分离碰撞组（内层组 ≠ 外层组）
- **内层质量 > 外层质量**（防止外层穿入内层）
- 支持 CSV 文件指定物理区域

### 胸部

调用专用方法处理：

```python
if physics_type == "胸":
    self.create_bust_physics(
        model, param_option, material_name,
        target_vertices, virtual_vertices, vertex_maps
    )
```

- 基准轴：`MVector3D(0, 0, -1)`（向前）
- 使用特殊的 N-style 关节连接

### 配饰（领带/丝带/袖子）

- 使用"单一摆动物体"预设
- 通过 VRoid 的揺れ幅（摆动幅度）参数控制
- 袖子通过专用流程"袖に物理を入れる"处理

---

## VRoid2Pmx 导入参数

针对从 VRoid Studio 导出的模型，不同部位使用不同默认参数：

| 部位标识 | 质量 | 柔软度 | 张力 | 特殊设置 |
|----------|------|--------|------|----------|
| 髪H（头发） | 1.0 | 2.7 | 3.8 | - |
| 耳（耳朵） | 0.8 | 5.0 | 3.0 | 父类型=中心 |
| CS/SK/CT（衣服） | 4.6 | 3.6 | 4.0 | 禁用水平关节重构 |

---

## PMX 文件读写

### 二进制读取刚体

```python
for rigidbody_idx in range(self.read_int(4)):
    rigidbody = RigidBody(
        name=self.read_text(),
        english_name=self.read_text(),
        bone_index=self.read_bone_index_size(),
        collision_group=self.read_int(1),       # 1字节
        no_collision_group=self.read_uint(2),   # 2字节无符号（16位掩码）
        shape_type=self.read_int(1),            # 1字节
        shape_size=self.read_Vector3D(),        # 3×float
        shape_position=self.read_Vector3D(),    # 3×float
        shape_rotation=self.read_Vector3D(),    # 3×float（弧度）
        mass=self.read_float(),
        linear_damping=self.read_float(),
        angular_damping=self.read_float(),
        restitution=self.read_float(),
        friction=self.read_float(),
        mode=self.read_int(1),                  # 1字节
    )
```

### 二进制读取关节

```python
for joint_idx in range(self.read_int(4)):
    joint = Joint(
        name=self.read_text(),
        english_name=self.read_text(),
        joint_type=self.read_int(1),
        rigidbody_index_a=self.read_rigidbody_index_size(),
        rigidbody_index_b=self.read_rigidbody_index_size(),
        position=self.read_Vector3D(),
        rotation=self.read_Vector3D(),
        translation_limit_min=self.read_Vector3D(),
        translation_limit_max=self.read_Vector3D(),
        rotation_limit_min=self.read_Vector3D(),
        rotation_limit_max=self.read_Vector3D(),
        spring_constant_translation=self.read_Vector3D(),
        spring_constant_rotation=self.read_Vector3D(),
    )
```

---

## 数学基础设施（Cython 加速）

`MMath.pyx` 提供的核心类型：

| 类型 | 功能 | 关键操作 |
|------|------|----------|
| MVector3D | 3D 向量 | 点积、叉积、归一化、长度 |
| MQuaternion | 四元数 | SLERP 插值、欧拉角转换、轴角构造 |
| MMatrix4x4 | 4×4 变换矩阵 | 逆矩阵、透视投影、LookAt |
| MCapsule | 胶囊碰撞体 | 线段投影 + 半径检测 |
| MSphere | 球体碰撞体 | 中心距离判定 |
| MSegment | 线段 | 最近点计算 |

---

## 版本演进

| 版本 | 时间 | 关键改进 |
|------|------|----------|
| 1.00.00 | 2021.11 | 初始版本：网格创建、参数配置、预设 |
| 1.00.01 | 2021.12 | 参数范围扩展（5→10）、预设功能 |
| 1.00.02 | 2021.12 | CSV 文件支持、混合权重计算 |
| 1.00.03 | 2022.1-2 | VRoid2Pmx 配置导入支持 |
| 2.00.00 | 2022.3-5 | 重大架构重构：新权重计算、布料模拟改进 |
| 2.00.01-04 | 2022.7-11 | 网格细分修复、关节定位改进 |
| 2.01.00-02 | 2023.2-3 | 默认关节定位优化、权重算法改进 |

---

## 设计亮点总结

1. **顶点聚类降维**：将高面数模型简化为可管理的虚拟顶点网格
2. **四方向关节网**：垂直 + 水平 + 对角形成完整的约束网络，有效防穿插
3. **贝塞尔曲线渐变**：非线性参数过渡，比线性插值更自然
4. **预设 + 微调**：12 种预设覆盖常见场景，再通过滑块精细调整
5. **Cython 加速**：数学和数据结构层用 Cython 编译，保证交互级响应速度
6. **迭代式防穿透**：最多 6 次迭代逐步收紧约束，平衡物理表现和穿模控制

---

## 对我们项目的启示

如果要开发类似工具，可借鉴的核心思路：

1. **PMX 读写层**：直接按 PMX 二进制规范读写，不依赖外部库
2. **顶点 → 网格映射**：将 3D 顶点组织为 2D 逻辑网格是关键抽象
3. **规则化参数推导**：基于骨骼链拓扑自动推算合理参数
4. **预设系统**：为不同材质/部位提供经验值模板
5. **可视化调参**：实时预览 + 滑块微调的工作流最符合用户习惯
