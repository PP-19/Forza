import zlib
import struct

# 解压并返回数据
def unzip(path):
    """解压一个"8字节头 + zlib块"格式的文件（自动兼容单块/多块）"""
    raw = open(path, 'rb').read()

    off = 0
    out = bytearray()
    block_i = 0
    while off < len(raw):
        comp_size, decomp_size = struct.unpack_from('<II', raw, off)
        print(f"第{block_i}块  压缩大小: {comp_size}  解压后大小: {decomp_size}")

        payload = raw[off + 8: off + 8 + comp_size]
        chunk = zlib.decompress(payload)

        if len(chunk) != decomp_size:
            raise ValueError(
                f"第{block_i}块解压长度不匹配：头部说 {decomp_size}，实际 {len(chunk)}"
            )

        out += chunk
        off += 8 + comp_size
        block_i += 1

    print(f"共 {block_i} 块，解压后总大小: {len(out)}")
    return bytes(out)

# 分析解压后的涂装数据（直接接收解压后的涂装数据作为参数）
def analyze_data(unzipped_data):
    magic = unzipped_data[0:4].decode('ascii')
    version = struct.unpack_from('<I', unzipped_data, 4)[0]
    lock_flag = struct.unpack_from('<I', unzipped_data, 8)[0]
    car_id_raw = struct.unpack_from('<I', unzipped_data, 0x10)[0]
    car_id = "%04d" % car_id_raw # carid补0

    # 动态扫描 yrvl 块
    yrvl_offset = None
    for i in range(len(unzipped_data) - 4):
        if unzipped_data[i:i + 4] == b'yrvl':
            yrvl_offset = i
            break

    if yrvl_offset is None:
        raise ValueError("未找到 yrvl 块")

    # 找到yrvl后第一个字符，判断游戏版本
    game_version_offset = yrvl_offset + 4
    game_version_byte = unzipped_data[game_version_offset:game_version_offset + 1]
    if game_version_byte == b'\x06':
        game_version = 'FH3'
    elif game_version_byte == b'\x07':
        game_version = 'FM7'
    elif game_version_byte == b'\x11':
        game_version = 'FH4'
    elif game_version_byte == b'\x12':
        game_version = 'FH5'
    elif game_version_byte == b'\x13':
        game_version = 'FH6'
    else:
        game_version = game_version_byte

    yrvl_size = struct.unpack_from('<I', unzipped_data, yrvl_offset + 4)[0]
    xuid = struct.unpack_from('<Q', unzipped_data, yrvl_offset + 8)[0]

    # 动态扫描 gyvl 块（涂装图层数据）
    gyvl_offset = None
    for i in range(len(unzipped_data) - 4):
        if unzipped_data[i:i + 4] == b'gyvl':
            gyvl_offset = i
            break

    # gyvl 数据范围：从 gyvl 开始到下一个 yrvl（或文件尾）
    if gyvl_offset:
        # 找下一个yrvl（第二个）
        next_yrvl = None
        for i in range(gyvl_offset + 4, len(unzipped_data) - 4):
            if unzipped_data[i:i + 4] == b'yrvl':
                next_yrvl = i
                break

        gyvl_end = next_yrvl if next_yrvl else len(unzipped_data)
        gyvl_data = unzipped_data[gyvl_offset:gyvl_end]
    else:
        gyvl_data = b''

    # 打印信息
    print(f"=== 涂装文件解析 ===")
    print(f"Magic: {magic}")
    print(f"Version: {version}")
    print(f"Lock Flag: {lock_flag} ({'锁定' if lock_flag == 1 else '解锁'})")
    print(f"CarID: {car_id}")
    print(f"游戏标识: {game_version}")
    print(f"yrvl位置: 0x{yrvl_offset:04x}")
    print(f"yrvl大小: {yrvl_size} 字节")
    print(f"XUID: {xuid}")
    print(f"XUID(HEX): 0x{xuid:016X}")
    print(f"gyvl位置: 0x{gyvl_offset:04x}" if gyvl_offset else "gyvl位置:  未找到")
    print(f"gyvl大小: {len(gyvl_data)} 字节")

    # 返回信息
    return {
        'magic': magic,
        'version': version,
        'lock_flag': lock_flag,
        'car_id': car_id,
        'xuid': xuid,
        'yrvl_offset': yrvl_offset,
        'yrvl_size': yrvl_size,
        'gyvl_offset': gyvl_offset,
        'gyvl_data': gyvl_data,  # 涂装的核心数据（图层、颜色、纹理）
        'unzipped_data': unzipped_data  # 完整解压数据
    }

# 保存数据
def save_data(data,path):
    # 保存
    with open(path, 'wb') as f:
        f.write(data)

    print(f'保存完成至: {path}')

# 压缩回去
def zipit(data,path):
    recompressed = zlib.compress(bytes(data), level=6)
    # 重建文件
    new_file = struct.pack('<I', len(recompressed))
    new_file += struct.pack('<I', len(data))
    new_file += recompressed

    # 保存新文件
    open(path, 'wb').write(new_file)  # 参数顺序修正
    print(f'完成！新文件已保存到: {path}')

# 使用示例
if __name__ == '__main__':
    data_path = r"E:\forza涂装测试\FM8_2533274963089594_2009_7482082447492911105"
    unzip_data = unzip(data_path)
    save_data(unzip_data,data_path)
    # analyze_data(unzip_data)

    # file_path = r"E:\forza涂装测试\FH6涂装1533"
    # with open(file_path, "rb") as f:
    #     datafile = f.read()
    #     zipit(datafile,file_path)
    # unzip_data = unzip(file_path)
    # analyze_data(unzip_data)