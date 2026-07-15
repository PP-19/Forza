from 涂装解析 import unzip,zipit,analyze_data
import struct

# 修改涂装信息
def modify_livery(path, xuid=None):
    raw_data = open(path, 'rb').read()

    unzip_data = unzip(raw_data)

    livery_info = analyze_data(unzip_data)

    xuid_offset = livery_info['xuid_offset']

    if xuid:
        xuid = int(xuid)
        packed_xuid = struct.pack('<Q', xuid) # 对xuid进行小端序反转

        data_mutable = bytearray(unzip_data) # 将 bytes 类型数据转换为可编辑的 bytearray
        data_mutable[xuid_offset : xuid_offset + 8] = packed_xuid
        unzip_data = bytes(data_mutable) # 将 bytearray 类型数据转换回 bytes

    zipped_data = zipit(unzip_data)

    # 保存
    with open(path, 'wb') as f:
        f.write(zipped_data)

    print(f'保存完成至: {path}')

# 使用示例
if __name__ == '__main__':
    data_path = r"E:\待整理涂装\FH3_2535438049816980_1607_7482257447168512001"
    modify_livery(
        data_path,
        xuid=2533274798710934
    )