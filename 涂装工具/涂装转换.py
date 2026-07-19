import struct
from pathlib import Path
from typing import Literal
from 涂装解析 import unzip,zipit,analyze_data

FH6_LIVERY_HEAD = Path(r"数据块/FH6_Livery_Head.bin").read_bytes()
FH6_LIVERY_TAIL = Path(r"数据块/FH6_Livery_Tail.bin").read_bytes()
FH6_LIVERY_HEADER = Path(r"数据块/FH6_Livery_Header.bin").read_bytes()

# 定义允许的 game 参数类型，输入游戏自动转换为可用文件
GameType = Literal['FH3', 'FM7', 'FH4', 'FH5', 'FH6']
def convert_livery(livery_file, target_game: GameType, carid=None):
    livery_file = Path(livery_file)

    # 先读取，然后解压涂装文件
    file_data = open(livery_file, 'rb').read()
    unzipped_data = unzip(file_data)

    livery_info = analyze_data(unzipped_data)

    # 拼接头尾数据块
    if target_game == 'FH6':
        result_data = bytearray(FH6_LIVERY_HEAD + livery_info['decal_data'] + FH6_LIVERY_TAIL)
    else:
        result_data = bytearray(FH6_LIVERY_HEAD + livery_info['decal_data'] + FH6_LIVERY_TAIL)

    # 重新计算涂装从 gyvl 到第2个 yrvl 的块大小，转小端序替换
    gyvl_pos_new = result_data.find(b'gyvl')
    yrvl_pos_new = result_data.find(b'yrvl', gyvl_pos_new)

    if yrvl_pos_new == -1:
        print("错误：在拼接后的数据中，未找到 gyvl 之后的 yrvl，无法计算大小")
        return

    # 计算新区间的大小（包含 gyvl，不含 yrvl）
    section_size = yrvl_pos_new - gyvl_pos_new
    size_bytes = struct.pack('<I', section_size) # 转换为 4 字节的小端序字节序列

    # 修改块大小数据
    if gyvl_pos_new >= 4:
        result_data[gyvl_pos_new - 4: gyvl_pos_new] = size_bytes
    else:
        print("错误：gyvl 前不足4个字节，无法写入")
        return

    # 修改carid
    if carid:
        carid_hex = struct.pack("<H", int(carid))
    else:
        carid_hex = unzipped_data[0x10:0x10+2]

    result_data[0x10:0x10 + 2] = carid_hex

    # --------- 修改车漆 ---------
    paint_blocks = livery_info['paint_blocks']
    body_paint_1 = paint_blocks[0]
    body_paint_2 = paint_blocks[8]
    body_paint_3 = paint_blocks[12]

    hood_paint_1 = paint_blocks[2]
    hood_paint_2 = paint_blocks[9]
    hood_paint_3 = paint_blocks[13]

    mirror_paint_1 = paint_blocks[3]
    mirror_paint_2 = paint_blocks[10]
    mirror_paint_3 = paint_blocks[14]

    wing_paint_1 = paint_blocks[4]
    wing_paint_2 = paint_blocks[11]
    wing_paint_3 = paint_blocks[15]

    windows_paint = paint_blocks[7]

    caliper_paint = paint_blocks[5]

    rim_paint_1 = paint_blocks[6]
    if livery_info['game_version'] not in ('FH3', 'FM7'):
        rim_paint_2 = paint_blocks[30]
        rim_paint_3 = paint_blocks[31]
        rim_paint_4 = paint_blocks[32]
        rim_paint_5 = paint_blocks[33]

    # 找到FH6中的车漆数据位置
    fh6_body_paint_1_pos = result_data.find(b"\x75\xA6\x39\xC8\xA7\xE8\xDB\xF7")
    fh6_body_paint_2_pos = result_data.find(b"\x57\xAA\x6A\x5A\xFA\x92\x6F\x49")
    fh6_body_paint_3_pos = result_data.find(b"\x17\x2B\x92\x11\x76\xB2\xE5\x48")

    fh6_hood_paint_1_pos = result_data.find(b"\x53\xD9\xE5\x7F\xD8\xE9\xC1\x6A")
    fh6_hood_paint_2_pos = result_data.find(b"\x11\x1C\x9A\xF2\xB5\x5F\xD9\x4F")
    fh6_hood_paint_3_pos = result_data.find(b"\xE1\xAF\x6B\x67\xB9\x34\xD4\x78")

    fh6_mirror_paint_1_pos = result_data.find(b"\x22\x11\x74\x0C\xF5\xF0\x5F\x1E")
    fh6_mirror_paint_2_pos = result_data.find(b"\xE2\xFA\x31\x05\x8D\x3B\x5F\x11")

    fh6_wing_paint_1_pos = result_data.find(b"\x9A\x31\xEE\x53\x02\x11\x48\xCD")
    fh6_wing_paint_2_pos = result_data.find(b"\xBA\xBB\xD8\x10\xFF\x6B\x50\x06")
    fh6_wing_paint_3_pos = result_data.find(b"\x98\x37\x6F\x6B\x63\x3D\x88\x9A")

    fh6_windows_paint_pos = result_data.find(b"\xA4\xF9\xFF\xA2\x1B\xFD\x82\x95")
    fh6_caliper_paint_pos = result_data.find(b"\xB9\x55\xDF\x43\x0A\x5E\x49\xA5")

    # 替换数据
    result_data[fh6_body_paint_1_pos + 9: fh6_body_paint_1_pos + 19] = body_paint_1.color
    result_data[fh6_body_paint_1_pos + 19: fh6_body_paint_1_pos + 27] = body_paint_1.material
    result_data[fh6_body_paint_2_pos + 9: fh6_body_paint_2_pos + 19] = body_paint_2.color
    result_data[fh6_body_paint_2_pos + 19: fh6_body_paint_2_pos + 27] = body_paint_2.material
    result_data[fh6_body_paint_3_pos + 9: fh6_body_paint_3_pos + 19] = body_paint_3.color
    result_data[fh6_body_paint_3_pos + 19: fh6_body_paint_3_pos + 27] = body_paint_3.material

    result_data[fh6_hood_paint_1_pos + 9: fh6_hood_paint_1_pos + 19] = hood_paint_1.color
    result_data[fh6_hood_paint_1_pos + 19: fh6_hood_paint_1_pos + 27] = hood_paint_1.material

    result_data[fh6_mirror_paint_1_pos + 9: fh6_mirror_paint_1_pos + 19] = mirror_paint_1.color
    result_data[fh6_mirror_paint_1_pos + 19: fh6_mirror_paint_1_pos + 27] = mirror_paint_1.material

    result_data[fh6_wing_paint_1_pos + 9: fh6_wing_paint_1_pos + 19] = wing_paint_1.color
    result_data[fh6_wing_paint_1_pos + 19: fh6_wing_paint_1_pos + 27] = wing_paint_1.material

    result_data[fh6_windows_paint_pos + 9: fh6_windows_paint_pos + 19] = windows_paint.color
    result_data[fh6_windows_paint_pos + 19: fh6_windows_paint_pos + 27] = windows_paint.material

    result_data[fh6_caliper_paint_pos + 9: fh6_caliper_paint_pos + 19] = caliper_paint.color
    result_data[fh6_caliper_paint_pos + 19: fh6_caliper_paint_pos + 27] = caliper_paint.material


    # --------- 修改完后保存 ---------
    # 将数据压缩回去
    zipped_data = zipit(result_data)

    # 保存涂装文件
    with open(livery_file.with_name('C_livery'), 'wb') as f:
        f.write(zipped_data)

    # 保存header文件
    header_data = bytearray(FH6_LIVERY_HEADER)
    header_data[0x7B:0x7B + 2] = carid_hex
    with open(livery_file.with_name('header'), 'wb') as f:
        f.write(header_data)

    print('完成，文件已保存')

if __name__ == "__main__":
    convert_livery(
        livery_file=r"C:\XboxGames\GameSave\pgs\u_2535438049816980_16D460\303\ContainersRoot\Livery_0247_20260715141558\FH3_2533274806382034_0460_7482257430324187137",
        target_game='FH6',
        carid=None
    )