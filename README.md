# Blender Song Architecture · 宋式木构

用 Blender 后台生成《澄江晓行》中的单项建筑。模型按米建造，带程序材质。亭桥、水磨和寺院从全景坐标平移到各自的局部原点，保留构件间距和转轴。造型来自影片对北宋建筑的推演，不宜用作古建测绘资料。

## 生成

在本仓库目录运行。若系统找不到 `blender`，可换用 Blender 可执行文件的完整路径。使用 Blender 自带的 Python 和 NumPy，无需另装依赖。

```sh
blender --background --factory-startup --disable-autoexec --python-exit-code 1 -P generate.py -- bridge output/bridge.blend
blender --background --factory-startup --disable-autoexec --python-exit-code 1 -P generate.py -- mill output/mill.blend
```

`--` 后依次填写类型和新文件名。脚本创建缺少的目录，拒绝覆盖已有文件。每个文件带一台预览相机和一盏日光灯。双击打开后可在视口检查网格，或按 F12 试渲染。

| 类型 | 资产 | 实测三角面数 |
|---|---|---:|
| `bridge` | 木构亭桥、桥脚与栏杆 | 601,254 |
| `mill` | 水磨、砖坝与附属院落 | 632,476 |
| `temple` | 云居院、重廊、山门和石塔 | 673,246 |
| `pavilion` | 攒尖亭 | 24,964 |
| `house` | 瓦舍 | 58,210 |
| `cottage` | 茅舍 | 101,470 |

水磨保留轮轴驱动，按空格可查看 24 帧每秒的运动。单项资产没有地形、水体和外部影片后期。要并入其他工程，可通过 **文件 → 追加** 选取生成文件中的「木构」集合。

## 文件与验证

[architecture.py](architecture.py) 保留全景项目的生成逻辑，供主场景调用 `architecture.build()`。[generate.py](generate.py) 负责单项生成、局部定位和预览构图。已用 Blender 5.3.1 在后台生成并重新打开全部六种结果，核查首帧相机覆盖范围、水磨运动和材质。表中按网格三角化后计数。
