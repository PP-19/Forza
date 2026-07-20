import zlib,struct

# 解压数据，接收 data 返回 data
def unzip(data):
    """解压一个"8字节头 + zlib块"格式的文件（自动兼容单块/多块）"""
    off = 0
    out = bytearray()
    block_i = 0
    while off < len(data):
        comp_size, decomp_size = struct.unpack_from('<II', data, off)
        # print(f"第{block_i}块  压缩大小: {comp_size}  解压后大小: {decomp_size}")

        payload = data[off + 8: off + 8 + comp_size]
        chunk = zlib.decompress(payload)

        if len(chunk) != decomp_size:
            raise ValueError(
                f"第{block_i}块解压长度不匹配：头部说 {decomp_size}，实际 {len(chunk)}"
            )

        out += chunk
        off += 8 + comp_size
        block_i += 1

    # print(f"共 {block_i} 块，解压后总大小: {len(out)}")
    return bytes(out)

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

# 车漆数据块，FM8版本
class PaintBlockFM8:
    def __init__(self, data: bytes):
        if len(data) != 40:
            raise ValueError("PaintBlock 必须是40字节")

        self.raw = bytearray(data)

        # 主副色RGBA及启用标识数据
        self.color = self.raw[3:13]

        # 不明数据及材质数据，前4个似乎表示整个车漆图层是否启用，后4个为材质数据
        self.material = self.raw[28:36]

        # FH6车漆块为 27个字节 = 8固定部位标识 + "02" + 10主副色 + 8不明数据及材质数据
        # 因此直接提取所需的后18个字节
        self.color_and_material = self.color + self.material


# 分析解压后的涂装数据（直接接收解压后的涂装数据作为参数）
def analyze_data(unzipped_data):
    magic = unzipped_data[0:4].decode('ascii')
    lock_flag = struct.unpack_from('<I', unzipped_data, 8)[0]
    car_id_raw = struct.unpack_from('<I', unzipped_data, 0x10)[0]
    carid = "%04d" % car_id_raw # carid补0

    # 扫描第一个yrvl位置
    yrvl_sig = b'yrvl'
    yrvl_1_offset = unzipped_data.find(yrvl_sig)
    if yrvl_1_offset == -1:
        raise ValueError("错误：涂装文件中未找到第1个 yrvl 特征码")

    # 通过一些特征判断是第几代游戏
    judge_byte = unzipped_data[yrvl_1_offset + 4:yrvl_1_offset + 5]
    if judge_byte == b'\x05':
        game_version = 'FM5'
    elif judge_byte == b'\x06':
        game_version = 'FH3'
    elif judge_byte == b'\x07':
        game_version = 'FM7'
    elif judge_byte == b'\x11':
        if unzipped_data[-4:] == b"yrvl":
            game_version = 'FH4'
        else:
            game_version = 'FH5'
    elif judge_byte == b'\x12':
        game_version = 'FH5'
    elif judge_byte == b'\x13':
        if yrvl_1_offset > 0x19:
            game_version = 'FM8'
        else:
            game_version = 'FH6'
    else:
        raise ValueError("未识别游戏版本")

    # 获取xuid信息
    xuid_offset = yrvl_1_offset + 8
    xuid = struct.unpack_from('<Q', unzipped_data, xuid_offset)[0]

    # 动态扫描 gyvl 位置（涂装图层数据起始）
    gyvl_sig = b'gyvl'
    gyvl_offset = unzipped_data.find(gyvl_sig)
    if gyvl_offset == -1:
        raise ValueError("错误：涂装文件中未找到 gyvl 特征码")

    # 扫描第2个yrvl位置（gyvl之后第一个yrvl）
    yrvl_2_offset = unzipped_data.find(yrvl_sig, gyvl_offset)
    if yrvl_2_offset == -1:
        raise ValueError("错误：涂装文件中未第2个 yrvl 特征码")

    # gyvl-yrvl 两者之间为贴花数据，完整提取（包含gyvl，不包含yrvl）
    decal_data = unzipped_data[gyvl_offset: yrvl_2_offset]
    # print(f"完成：提取 gyvl - yrvl 完整数据（包含gyvl，不包含yrvl），大小为 {len(extracted_data)} 字节")

    # 获取车漆数据
    # 先找到第三个yrvl
    yrvl_3_offset = unzipped_data.find(yrvl_sig, yrvl_2_offset + 1)
    if yrvl_3_offset == -1:
        raise ValueError("错误：涂装文件中未找到第3个 yrvl 特征码")

    paint_start = yrvl_3_offset + 4  # 漆面数据开始位置
    paint_blocks = []

    if game_version != 'FH6':
        offset_temp = paint_start
        while offset_temp + 40 <= len(unzipped_data):
            block = PaintBlockFM8(unzipped_data[offset_temp:offset_temp + 40])
            paint_blocks.append(block)
            offset_temp += 40

        if len(paint_blocks) == 20:
            game_version = 'FH2'

    # 提取yrvl2与yrvl3之间的贴花计数区
    decal_count = unzipped_data[yrvl_2_offset + 4:yrvl_2_offset + 28]

    # 返回信息
    info_dict =  {
        'magic': magic, # 类型
        'lock_flag': lock_flag, # 锁定标志
        'carid': carid, # 车辆id
        'xuid': xuid, # 创建者xuid
        'xuid_offset': xuid_offset,  # 创建者xuid位置
        'game_version': game_version, # 适用游戏
        'yrvl_1_offset': yrvl_1_offset, # yrvl(第1个)位置
        'gyvl_offset': gyvl_offset, # gyvl位置
        'decal_data': decal_data, # 提取的涂装贴花数据
        'decal_count': decal_count,  # 提取的贴花区域计数数据
        'paint_blocks': paint_blocks,  # 提取的车漆数据块
        'unzipped_data': unzipped_data  # 完整解压数据
    }

    return info_dict

if __name__ == '__main__':
    path = r"E:\FM7_2533274792458009_1525_7482104911669235713"
    raw_data = open(path, 'rb').read()
    unzip_data = unzip(raw_data)

    livery_info = analyze_data(unzip_data)

    # print涂装信息
    for key, value in livery_info.items():
        if key not in ('decal_data', 'paint_blocks', 'unzipped_data'):
            print(f"{key}：{value}")