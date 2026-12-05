# How it works

对目标程序做静态分析后整理出的完整结构。换版本时按这里的锚点重新定位。

## 目标程序

`SKM6126激活程序.exe`，PE 内部名 `UniversalOfflineActivator`，.NET Framework 4.7.2，Themida 加壳。

壳的处理方式：进程跑起来之后，metadata 和 IL 都是**明文**躺在内存里，只有还没执行过的方法体是加密的。所以不必静态脱壳，直接注入进去用反射调用就行——被调用时 CLR 会自己解密方法体。

关键类型（命名空间 `UniversalOfflineActivator`）：

| 类型 | 作用 |
|---|---|
| `Activator`（Form） | 主窗体，字段 `pluginRootPath` / `omsiRootPath` / `machineCode` |
| `RegUtils` | 静态工具类：`recursiveDecryptBasic/Extend`、`writeFile`、`init`（公钥） |
| `Properties.Resources` | 4 个 `.bus` 的资源 getter |

## 机器码

```
machineCode = Base64("SakuraU12" + WMI ProcessorId + 网卡 PermanentAddress)
```

`Activator` 构造时算好存进字段。

## 注册码校验

```
verifyCode(machineCode, code):
    cipher = Pkcs1Encoding(RsaEngine())
    cipher.Init(false, publicKey)          // 公钥解密 = 验签
    plain  = cipher.ProcessBlock(code)
    return plain == machineCode
```

两把 1024 位 RSA 公钥硬编码在 `RegUtils.init()` 里，分别对应「基础版」和「扩展版」。私钥在作者手里，签名造不出来。

**但这道门后面没有锁**——注册码只决定要不要执行后面的步骤，不参与任何数据解密。

## 四样被门控的产物

### 1. 四个 `.bus`

纯 .NET 资源，`Resources.get_SKM6126BEVG5F()` / `get_SKM6126BEVG5L()` / `get_SKM6126BEVG5M()` / `get_SKM6106BEVG1()` 直接返回 `byte[]`。激活时 `File.WriteAllBytes(pluginRoot + name + ".bus", data)`。

### 2. 模型"加密"

`RegUtils.decryptByte(byte[] data)` 的实际动作：

```
每 3 个字节为一组，第 0 个字节 + 1
```

逆运算就是 `-1`。所以磁盘上加密过的 `.o3d` 头部是 `83 19 01 16`，解密后是 `84 19 01 17`。文件大小完全不变。

四个模型目录各走一个入口：

| 目录 | 方法 |
|---|---|
| `Model\6126NJ\` | `recursiveDecryptBasic` |
| `Model\6126ZZ\` | `recursiveDecryptExtend` |
| `Model\6106SH\` | `recursiveDecryptExtend` |
| `Model\6126GZ\` | `recursiveDecryptExtend` |

全车 1743 个 `.o3d` 都在这四个目录下。

### 3. 校验图 ↔ 脚本门控

这是第二个反盗版，也是最隐蔽的一层。

**安装包里的 `AI.osc` 只有 5674 字节**，通篇一个 `{macro:ai_frame}`，**没有任何 `{init}` 或 `{frame}` 标记**。

而 OMSI 只执行带这两种标记的脚本段。全车所有 `.osc` 里，唯一带 `{frame}` 的就是 `AI.osc`，而它里面的 `frame_call` 才是一整车的主循环：

```
Engine_Frame / Antrieb_Frame / Elec_Frame / Door_frame / cockpit_frame /
lights_frame / wiper_frame / Auspuff / bremse / klappern / ... / ticketprinter_frame
```

所以**没激活 = 没有 `{frame}` = 一秒都不执行**。表现就是点不着火、仪表全黑、车门不动——看起来像"防盗版锁"，本质是脚本入口被删了。

激活时 `addVerifyBasic` / `addVerifyExtend` 往 `AI.osc` 追加两段：

```omsi
{init}
    ' 从 Texture\SummerSeason\Summer 读像素
    ' 基础段：(130,0) (132,0) (134,0)
    ' 扩展段：(136,0) (138,0) (140,0)
    ' 拼成 RGB 数字串，与硬编码值比较
    ' 相等 → test_test1 = 1，否则 0
    (M.L.init_system_call)
{end}

{frame}
    (L.L.test_test1) 1 =
    {if}
        (M.L.frame_call)
    {endif}
{end}
```

两段的坐标不同，但比较的是**同一个哈希**——因为 `drawImgBasic(hash)` 和 `addVerifyBasic(osc, hash)` 拿的是同一个 `hash` 参数，图里的值天生等于脚本里的值。

`hash = Activator.myHash(machineCode)`。换成任意偶数位数字串同样成立，因为它只是被同一个双方共用。

### 4. `Texture\Schedule.bmp`

`RegUtils.writeFile(path, machineCode)` 把机器码画成一张 2.55 MB 的仪表贴图。

## 激活顺序

`Dumper.cs` 复刻的就是原程序的执行顺序：

```
1. Resources.get_*  → 4 个 .bus
2. recursiveDecryptBasic("Model\6126NJ\")
   recursiveDecryptExtend("Model\6126ZZ\") / 6106SH / 6126GZ
3. hash = myHash(machineCode)
   drawImgBasic(hash)    + addVerifyBasic(pluginRoot + "Script System\AI\AI.osc", hash)
   drawImgExtend(hash)   + addVerifyExtend(pluginRoot + "Script System\AI\AI.osc", hash)
4. writeFile(pluginRoot + "Texture\Schedule.bmp", machineCode)
5. 写 basic.lock / extended.lock（让激活程序自己也认为已激活）
```

`verifyCode` 全程没被调用。

## 注入链

```
inject.exe <pid> <stub.dll>
    OpenProcess(PROCESS_CREATE_THREAD | VM_OPERATION | VM_WRITE)
    VirtualAllocEx → WriteProcessMemory(dll path)
    CreateRemoteThread(LoadLibraryW)

stub.dll!DllMain(DLL_PROCESS_ATTACH)
    CreateThread → Work()
        CLRCreateInstance(CLSID_CLRMetaHost)
        GetRuntime(L"v4.0.30319")
        GetInterface(CLSID_CLRRuntimeHost)
        ExecuteInDefaultAppDomain(
            <stub所在目录>\Dumper.dll, "Dumper", "Main", <stub所在目录>\dump_out.txt)

Dumper.dll!Main(outPath)
    遍历 AppDomain.CurrentDomain.GetAssemblies() 找 UniversalOfflineActivator
    遍历 Application.OpenForms 找 Activator 窗体实例
    读字段 pluginRootPath / omsiRootPath / machineCode
    反射调用上表方法，日志写 outPath
```

注入时机：激活程序主界面（`WindowsForms10.Window.8...` 窗口类）出现之后。之前注入会拿不到窗体实例。

## 换版本怎么办

按这个顺序重新找锚点：

1. `strings` 或 dnSpy 找 `UniversalOfflineActivator` 的命名空间和方法名
2. 确认资源 getter 名字（`get_SKM6126BEVG5F` 之类）
3. 确认四个模型目录名
4. 确认 `AI.osc` 追加段的像素坐标和哈希字面量
5. 改 `Dumper.cs` 里的字符串，重新编译

`tools/cfgcheck.py` 和 `tools/refcheck2.py` 可以把 `.cfg` / `.bus` / `.osc` 的引用链扫一遍，确认解出来的车包没缺文件。
