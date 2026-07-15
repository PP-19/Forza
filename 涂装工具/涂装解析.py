import zlib,struct

# 解压数据，接收 data 返回 data
def unzip(data):
    # 从偏移8开始解压
    unzipped_data = zlib.decompress(data[8:])

    return unzipped_data

# 压缩数据，接收 data 返回 data
def zipit(data):
    recompressed = zlib.compress(bytes(data), level=6)

    # 重建文件数据
    new_data = struct.pack('<I', len(recompressed))
    new_data += struct.pack('<I', len(data))
    new_data += recompressed

    return new_data


# 分析解压后的涂装数据（直接接收解压后的涂装数据作为参数）
def analyze_data(unzipped_data):
    magic = unzipped_data[0:4].decode('ascii')
    lock_flag = struct.unpack_from('<I', unzipped_data, 8)[0]
    car_id_raw = struct.unpack_from('<I', unzipped_data, 0x10)[0]
    carid = "%04d" % car_id_raw # carid补0

    # 动态扫描 yrvl 块
    yrvl_offset = None
    for i in range(len(unzipped_data) - 4):
        if unzipped_data[i:i + 4] == b'yrvl':
            yrvl_offset = i
            break

    if yrvl_offset is None:
        raise ValueError("未找到 yrvl 块")

    # 通过一些特征判断是第几代游戏
    if yrvl_offset > 0x19:
        if yrvl_offset > 0x1A:
            game_version = 'FM8'
        else:
            game_version = 'FH6'
    else:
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
        else:
            raise ValueError("未识别游戏版本")

    xuid_offset = yrvl_offset + 8
    xuid = struct.unpack_from('<Q', unzipped_data, xuid_offset)[0]

    # 动态扫描 gyvl 块（涂装图层数据）
    gyvl_offset = None
    for i in range(len(unzipped_data) - 4):
        if unzipped_data[i:i + 4] == b'gyvl':
            gyvl_offset = i
            break
    if gyvl_offset is None:
        raise ValueError("未找到 gyvl 块")

    # 返回信息
    info_dict =  {
        'magic': magic, # 类型
        'lock_flag': lock_flag, # 锁定标志
        'carid': carid, # 车辆id
        'xuid': xuid, # 创建者xuid
        'xuid_offset': xuid_offset,  # 创建者xuid位置
        'game_version': game_version, # 适用游戏
        'yrvl_offset': yrvl_offset, # yrvl(第1个)位置
        'gyvl_offset': gyvl_offset, # gyvl位置
        'unzipped_data': unzipped_data  # 完整解压数据
    }

    return info_dict

if __name__ == '__main__':
    path = r"E:\待整理涂装\FH3_2535438049816980_1281_7482257467439583233"
    raw_data = open(path, 'rb').read()
    unzip_data = unzip(raw_data)

    livery_info = analyze_data(unzip_data)

    # print涂装信息
    for key, value in livery_info.items():
        if key != 'unzipped_data':
            print(f"{key}：{value}")