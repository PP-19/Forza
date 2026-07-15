import zlib
import struct

def parse_livery(filepath):
    """
    解析涂装文件，返回结构化数据
    """
    raw = open(filepath, 'rb').read()

    # 解压
    comp_size = struct.unpack_from('<I', raw, 0)[0]
    decomp_size = struct.unpack_from('<I', raw, 4)[0]
    decompressed = bytearray(zlib.decompress(raw[8:]))

    # 解析头部
    magic = decompressed[0:4].decode('ascii')
    version1 = struct.unpack_from('<I', decompressed, 4)[0]
    version2 = struct.unpack_from('<I', decompressed, 8)[0]
    lock_flag = decompressed[0x08]
    livery_id = struct.unpack_from('<I', decompressed, 0x10)[0]

    # 动态扫描 yrvl 块
    yrvl_off = None
    for i in range(len(decompressed) - 4):
        if decompressed[i:i + 4] == b'yrvl':
            yrvl_off = i
            break

    if yrvl_off is None:
        raise ValueError("未找到 yrvl 块")

    yrvl_size = struct.unpack_from('<I', decompressed, yrvl_off + 4)[0]
    xuid = struct.unpack_from('<Q', decompressed, yrvl_off + 8)[0]

    # 动态扫描 gyvl 块（涂装图层数据）
    gyvl_off = None
    for i in range(len(decompressed) - 4):
        if decompressed[i:i + 4] == b'gyvl':
            gyvl_off = i
            break

    # gyvl 数据范围：从 gyvl 开始到下一个 yrvl（或文件尾）
    if gyvl_off:
        # 找下一个yrvl（第二个）
        next_yrvl = None
        for i in range(gyvl_off + 4, len(decompressed) - 4):
            if decompressed[i:i + 4] == b'yrvl':
                next_yrvl = i
                break

        gyvl_end = next_yrvl if next_yrvl else len(decompressed)
        gyvl_data = decompressed[gyvl_off:gyvl_end]
    else:
        gyvl_data = b''

    # 打印信息
    print(f"=== 涂装文件解析 ===")
    print(f"文件路径: {filepath}")
    print(f"Magic:     {magic}")
    print(f"Version:   {version1}.{version2}")
    print(f"Lock Flag: {lock_flag} ({'锁定' if lock_flag == 1 else '解锁'})")
    print(f"Livery ID: {livery_id}")
    print(f"yrvl位置:  0x{yrvl_off:04x}")
    print(f"yrvl大小:  {yrvl_size} 字节")
    print(f"XUID:      {xuid} (0x{xuid:016X})")
    print(f"gyvl位置:  0x{gyvl_off:04x}" if gyvl_off else "gyvl位置:  未找到")
    print(f"gyvl大小:  {len(gyvl_data)} 字节")
    print()

    return {
        'magic': magic,
        'version1': version1,
        'version2': version2,
        'lock_flag': lock_flag,
        'livery_id': livery_id,
        'xuid': xuid,
        'yrvl_offset': yrvl_off,
        'yrvl_size': yrvl_size,
        'gyvl_offset': gyvl_off,
        'gyvl_data': gyvl_data,  # 涂装的核心数据（图层、颜色、纹理）
        'full_decompressed': decompressed  # 完整解压数据
    }


def replace_livery_data(source_path, target_path, output_path):
    """
    把 source 涂装的 gyvl 数据替换到 target 涂装里
    保留 target 的 XUID、lock_flag 等元信息
    """
    source = parse_livery(source_path)
    target = parse_livery(target_path)

    # 构建新数据
    new_data = bytearray(target['full_decompressed'])

    # 替换 gyvl 块
    target_gyvl_off = target['gyvl_offset']
    target_gyvl_end = target_gyvl_off + len(target['gyvl_data'])

    # 删除旧 gyvl，插入新 gyvl
    new_data = (new_data[:target_gyvl_off] +
                source['gyvl_data'] +
                new_data[target_gyvl_end:])

    # 重新压缩
    recompressed = zlib.compress(bytes(new_data), level=6)
    new_file = struct.pack('<I', len(recompressed))
    new_file += struct.pack('<I', len(new_data))
    new_file += recompressed

    open(output_path, 'wb').write(new_file)
    print(f"✓ 已将涂装数据替换并保存到: {output_path}")


# 使用示例
if __name__ == '__main__':
    # # 只解析查看
    # info = parse_livery(r'E:\path\to\C_livery')

    # 替换涂装数据
    replace_livery_data(
        source_path=r"D:\forza涂装解锁测试\Livery_3650_20260515134424\C_livery",  # 源涂装（提取图层数据）
        target_path=r"D:\forza涂装解锁测试\Livery_3650_20260515144608\C_livery",    # 目标涂装（保留XUID和ID）
        output_path=r"D:\forza涂装解锁测试\Livery_3650_20260515144608\C_livery - 副本"
    )