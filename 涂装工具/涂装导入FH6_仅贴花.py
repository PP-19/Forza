import zlib
import struct
from pathlib import Path
from typing import Literal

FH6_LIVERY_HEAD = Path(r"数据块/FH6_Livery_Head.bin").read_bytes()
FH6_LIVERY_TAIL = Path(r"数据块/FH6_Livery_Tail.bin").read_bytes()
FH6_LIVERY_HEADER = Path(r"数据块/FH6_Livery_Header.bin").read_bytes()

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

# 压缩数据，接收 data 返回 data，！！FM8的 page_size 为 32768 ，其他的默认！！
def zipit(data, page_size=None, level=6):
    """压缩回 "8字节头 + zlib块" 格式（自动支持单块/多页）"""
    data = bytes(data)
    out = bytearray()

    if page_size is None:
        # 单块模式
        recompressed = zlib.compress(data, level=level)
        out += struct.pack('<II', len(recompressed), len(data))
        out += recompressed
    else:
        # 多页模式：按 page_size 切块，每块单独压缩
        off = 0
        while off < len(data):
            chunk = data[off: off + page_size]
            recompressed = zlib.compress(chunk, level=level)
            out += struct.pack('<II', len(recompressed), len(chunk))
            out += recompressed
            off += page_size

    return bytes(out)


# 定义允许的 game 参数类型，输入游戏自动转换为可用文件
GameType = Literal['FH3', 'FM7', 'FH4', 'FH5', 'FH6']
def convert_livery(livery_file, target_game: GameType, carid=None):
    livery_file = Path(livery_file)
    # 先解压涂装文件
    source_data = unzip(livery_file)

    # 提取涂装文件的 gyvl 和第2个 yrvl 之间的数据
    gyvl_sig = b'gyvl'
    yrvl_sig = b'yrvl'

    gyvl_pos = source_data.find(gyvl_sig)
    if gyvl_pos == -1:
        print("错误：涂装文件中未找到 gyvl 特征码")
        return

    yrvl_pos = source_data.find(yrvl_sig, gyvl_pos)
    if yrvl_pos == -1:
        print("错误：涂装文件中，gyvl 之后未发现 yrvl")
        return

    # 完整提取 gyvl-yrvl 两者之间的数据
    extracted_data = source_data[gyvl_pos : yrvl_pos]
    # print(f"完成：提取 gyvl - yrvl 完整数据（包含gyvl，不包含yrvl），大小为 {len(extracted_data)} 字节")

    # 拼接头尾数据块
    if target_game == 'FH6':
        result_data = bytearray(FH6_LIVERY_HEAD + extracted_data + FH6_LIVERY_TAIL)
    else:
        result_data = bytearray(FH6_LIVERY_HEAD + extracted_data + FH6_LIVERY_TAIL)

    # 重新计算涂装从 gyvl 到第2个 yrvl 的块大小，转小端序替换
    gyvl_pos_new = result_data.find(gyvl_sig)
    yrvl_pos_new = result_data.find(yrvl_sig, gyvl_pos_new)

    if yrvl_pos_new == -1:
        print("错误：在拼接后的数据中，未找到 gyvl 之后的 yrvl，无法计算大小")
        return

    # 计算新区间的大小（包含 gyvl，不含 yrvl）
    section_size = yrvl_pos_new - gyvl_pos_new
    # print(f"计算：新区间大小为 {section_size} 字节 (16进制: 0x{section_size:X})")

    # 转换为 4 字节的小端序字节序列
    size_bytes = struct.pack('<I', section_size)

    # 修改块大小数据
    if gyvl_pos_new >= 4:
        result_data[gyvl_pos_new - 4: gyvl_pos_new] = size_bytes
        # print(
        #     f"完成：已将新大小写入 gyvl 前4字节（偏移 0x{gyvl_pos_new - 4:X}-0x{gyvl_pos_new - 1:X}），"
        #     f"字节序列: {' '.join(f'{b:02X}' for b in size_bytes)}"
        # )
    else:
        print("错误：gyvl 前不足4个字节，无法写入")
        return

    # 修改carid
    if carid:
        carid_hex = struct.pack("<H", int(carid))
    else:
        carid_hex = source_data[0x10:0x10+2]

    result_data[0x10:0x10 + 2] = carid_hex

    # 将数据压缩回去
    zipped_data = zipit(result_data)

    # 保存涂装文件
    with open(livery_file.with_name('C_livery'), 'wb') as f:
        f.write(zipped_data)

    # 保存header文件
    header_data = bytearray(FH6_LIVERY_HEADER)
    header_data[0x7B:0x7B+2] = carid_hex
    with open(livery_file.with_name('header'), 'wb') as f:
        f.write(header_data)

    print('完成，文件已保存')

if __name__ == "__main__":
    convert_livery(
        livery_file=r"C:\XboxGames\GameSave\pgs\u_2535438049816980_16D460\296\ContainersRoot\Livery_0247_20260715141558\FM8_2533274963089594_2422_7482082456460333057",
        target_game='FH6',
        carid=None
    )