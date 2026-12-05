# SKM6126 Unpacker

从 OMSI 2 车包 **SKM6126 系列**的离线激活器里直接导出车辆文件，不需要注册码。

> Unpacks the SKM6126 OMSI 2 bus pack straight out of its offline activator (a Themida-packed .NET app), skipping the RSA registration gate entirely.

**This repository contains no copyrighted game assets.** It ships source code
only — no `.bus`, no `.o3d`, no textures, no audio, no prebuilt binaries. What it
documents is an interoperability procedure: how the activator writes out files
it already carries, so that an owner of the pack can run it on their own machine.
Any vehicle content stays with its author.

**本仓库不含任何受版权保护的车辆资源**，只有源码。这里记录的是互操作流程——
激活器如何把自身携带的文件写到磁盘，供车包持有者在本机使用。

---

## 背景

车包的发布形式是「扩展版安装程序」+「激活程序」两个 exe。安装程序会把车模贴图铺好，但：

- 4 个 `.bus` 车辆定义**不在**安装结果里
- 全部 `.o3d` 模型的头部被打成 `83 19 01 16`，正版是 `84 19 01 17`
- 整车脚本入口 `Script System\AI\AI.osc` 只有 5674 字节，通篇宏定义，**没有 `{init}` / `{frame}`**
- 少一张 `Texture\SummerSeason\Summer` 校验图和一块 `Texture\Schedule.bmp`

这四样东西都由激活程序在「验证注册码通过之后」才写出。而 OMSI 只执行带 `{init}` / `{frame}` 标记的脚本段，所以未激活的车**一秒都不运行**——点不着火、仪表全黑、车门不动。

## 为什么可以不解注册码

注册码是 RSA 签名（`Pkcs1Encoding(RsaEngine())` 验签，私钥在作者手里），本身造不出来。但**门后没有锁**：

| 环节 | 实现 |
|---|---|
| 4 个 `.bus` | 激活程序自己的 .NET 资源，`Resources.get_SKM6126BEVG5F()` 之类直接返回明文 |
| 模型"加密" | `decryptByte()`：每 3 字节的第 0 字节 `+1`，逆运算就是 `-1` |
| 校验图 ↔ 脚本 | `drawImgBasic(hash)` 画进 PNG 的值，正是 `addVerifyBasic(AI.osc, hash)` 写进脚本的值，**同一来源，天然自洽** |

所以只要让激活程序按它自己的顺序把这些步骤跑一遍，`verifyCode` 一次都不用调。

## 原理

```
activator.exe  ──inject──>  stub.dll  ──CLR──>  Dumper.dll
                                                   │
                                                   ├─ 反射找到 Activator 窗体实例
                                                   ├─ 读 pluginRootPath / machineCode
                                                   ├─ Resources.get_* → 写 4 个 .bus
                                                   ├─ RegUtils.recursiveDecryptBasic/Extend
                                                   │    (6126NJ / 6126ZZ / 6106SH / 6126GZ)
                                                   ├─ myHash(machineCode)
                                                   ├─ drawImgBasic + addVerifyBasic
                                                   ├─ drawImgExtend + addVerifyExtend
                                                   └─ RegUtils.writeFile(Schedule.bmp)
```

`inject.exe` 用 `CreateRemoteThread` + `LoadLibraryW` 把 `stub.dll` 塞进激活程序进程；`stub.dll` 取宿主已加载的 CLR，`ExecuteInDefaultAppDomain` 进入 `Dumper.dll`；`Dumper.dll` 全程走反射，只调激活程序自己的方法。

## 用法

### 点开即用（推荐）

从 [Releases](https://github.com/fksakura/SKM6126-Unpacker/releases) 下载
`SKM6126-Unpacker-v1.0.0-win-x86.zip`，解压到任意目录，然后：

1. 先跑「扩展版安装程序」，装到你的 OMSI 2 根目录（含 `Vehicles\`、`Script System\` 的那一层）
2. 把激活程序（`*激活*.exe`）放到解压出来的文件夹里
3. 双击 `Unpack.exe`，按提示确认 OMSI 根目录

不需要编译，不需要 Python，不需要 Visual Studio。整个包 143 KB。

也可以带参数直接跑：

```bat
Unpack.exe "E:\你的OMSI根目录"
Unpack.exe "E:\你的OMSI根目录" --activator "D:\路径\激活程序.exe"
```

> **杀软会把 `Unpack.exe` / `inject.exe` 标成 HackTool 一类。** 它们用
> `CreateRemoteThread` + `LoadLibraryW` 做 DLL 注入，这是所有进程注入工具的
> 共同特征，不是打包失误。跑之前给文件夹加一次排除项即可。

### 从源码跑（需要 Python）

1. 先跑「扩展版安装程序」，装到你的 OMSI 2 根目录（含 `Vehicles\`、`Script System\` 的那一层）
2. `build.cmd` 编译
3. 执行：

```bat
python tools\crack_run.py --root "E:\你的OMSI根目录"
```

脚本会：启动激活程序 → 自动填「请选择OMSI主程序」对话框 → 等主界面出现 → 注入 → 等 `dump_out.txt` → 关掉激活程序 → 打印结果。

选项：

| 参数 | 作用 |
|---|---|
| `--keep` | 完成后不关激活程序，方便看它自己的界面 |

## 输出

| 产物 | 位置 |
|---|---|
| 4 个车辆定义 | `Vehicles\SKM6126 series\*.bus` |
| 模型解密 | `Model\6126NJ`、`6126ZZ`、`6106SH`、`6126GZ` 下 1743 个 `.o3d` |
| 校验图 | `Texture\SummerSeason\Summer` |
| 仪表贴图 | `Vehicles\SKM6126 series\Texture\Schedule.bmp` |
| 脚本门控 | `Script System\AI\AI.osc` 追加读图比对段 |

可用车型：`SKM6126BEVG5F`（南京）、`SKM6126BEVG5L`（郑州）、`SKM6126BEVG5M`（广州南沙）、`SKM6106BEVG1`（上海巴士一公司）。

## 自检

```bat
python tools\check_install.py  "E:\你的OMSI根目录"   :: .bus 引用是否齐全
python tools\verify_gate.py    "E:\你的OMSI根目录"   :: AI.osc 门控是否通过（能否点火）
python tools\cfgcheck.py                             :: 扫 .cfg/.bus/.osc 的资源引用
```

**重装车包后必须重跑一次**：安装程序会把 `.o3d` 还原成加密态、`.bus` 删掉、`AI.osc` 打回 5674 字节。

## 构建

```bat
build.cmd
```

需要 Visual Studio 2022（C++ 桌面工作负载）+ .NET Framework 4.x。产物落在 `bin\`：

| 文件 | 语言 | 说明 |
|---|---|---|
| `inject.exe` | C++ x86 | `CreateRemoteThread` + `LoadLibraryW` |
| `stub.dll` | C++ x86 | 取 `ICLRRuntimeHost`，调 `ExecuteInDefaultAppDomain`；路径从自身目录推导，无硬编码 |
| `Dumper.dll` | C# | 反射执行激活步骤，日志写 `dump_out.txt` |

注意目标进程是 **32 位**，所以 `inject.exe` 和 `stub.dll` 必须编译成 x86。

## 目录

```
src/     Dumper.cs  stub.cpp  inject.cpp
tools/   crack_run.py  check_install.py  verify_gate.py  cfgcheck.py  refcheck2.py
docs/    HOW_IT_WORKS.md
build.cmd
```

## 边界

- 车包内容本身没有加密，本项目只是把作者「激活后才给你」的文件提前取出来
- `.bus` / `.o3d` / 贴图的版权归车包作者；本项目只发布调用流程的代码，不附带任何车辆资源
- 仅适用于本仓库描述的这一版激活程序（内部名 `UniversalOfflineActivator`，.NET 4.7.2 + Themida）。换了版本，资源名和方法名都可能变，需要按 `docs/HOW_IT_WORKS.md` 重新定位

## License

**Public domain / Unlicense** — 全文见 `LICENSE`。

本仓库的代码不主张任何版权：作者把全部著作权利益奉献给公有领域，任何人都可以
任意使用、修改、分发，不需要署名，也没有任何附加义务。

This is free and unencumbered software released into the public domain. Anyone
is free to copy, modify, publish, use, compile, sell, or distribute it, in source
or binary form, for any purpose. It comes **AS IS**, without warranty of any kind.
