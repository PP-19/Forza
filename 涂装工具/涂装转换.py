import struct
from pathlib import Path
from typing import Literal
from 涂装解析 import unzip,zipit,analyze_data

FH6_LIVERY_HEAD = Path(r"数据块/FH6_Livery_Head.bin").read_bytes()
FH6_LIVERY_TAIL = Path(r"数据块/FH6_Livery_Tail.bin").read_bytes()
FH6_LIVERY_HEADER = Path(r"数据块/FH6_Livery_Header.bin").read_bytes()

# Forza车漆部位标识，列表第1项是FH6车漆部位的的固定标识头，第2项是FH6之前的Forza车漆部位索引
FORZA_PAINT_DIC = {
    'body_paint_1': [bytes.fromhex('75 A6 39 C8 A7 E8 DB F7'), 0],
    'body_paint_2': [bytes.fromhex('57 AA 6A 5A FA 92 6F 49'), 8],
    'body_paint_3': [bytes.fromhex('17 2B 92 11 76 B2 E5 48'), 12],

    'hood_paint_1': [bytes.fromhex('53 D9 E5 7F D8 E9 C1 6A'), 2],
    'hood_paint_2': [bytes.fromhex('11 1C 9A F2 B5 5F D9 4F'), 9],
    'hood_paint_3': [bytes.fromhex('E1 AF 6B 67 B9 34 D4 78'), 13],

    'mirror_paint_1': [bytes.fromhex('22 11 74 0C F5 F0 5F 1E'), 3],
    'mirror_paint_2': [bytes.fromhex('E2 FA 31 05 8D 3B 5F 11'), 10],
    'mirror_paint_3': [bytes.fromhex('E0 F8 16 EF 8F ED E6 23'), 14],

    'wing_paint_1': [bytes.fromhex('9A 31 EE 53 02 11 48 CD'), 4],
    'wing_paint_2': [bytes.fromhex('BA BB D8 10 FF 6B 50 06'), 11],
    'wing_paint_3': [bytes.fromhex('98 37 6F 6B 63 3D 88 9A'), 15],

    'windows_paint': [bytes.fromhex('A4 F9 FF A2 1B FD 82 95'), 7],

    'caliper_paint': [bytes.fromhex('B9 55 DF 43 0A 5E 49 A5'), 8],

    'rim_f_1': [bytes.fromhex('78 DE 64 07 45 5E 92 B8'), 6],
    'rim_f_2': [bytes.fromhex('22 7F FC 9E 86 B6 ED 15'), 30],
    'rim_f_3': [bytes.fromhex('3D E8 91 E1 3B D3 07 24'), 31],
    'rim_f_4': [bytes.fromhex('18 D3 20 F3 0B F8 4D 56'), 32],
    'rim_f_5': [bytes.fromhex('11 4F 70 6C EF B1 8B 81'), 33],

    'rim_r_1': [bytes.fromhex('43 E7 7A FA E8 B1 13 66'), 6],
    'rim_r_2': [bytes.fromhex('11 E7 17 CF A8 BD 3C 3A'), 30],
    'rim_r_3': [bytes.fromhex('50 D9 7F 47 21 EA 38 C3'), 31],
    'rim_r_4': [bytes.fromhex('63 90 EA 14 E7 80 15 0F'), 32],
    'rim_r_5': [bytes.fromhex('64 EF B6 EA 85 95 4E 87'), 33],
}

# 定义允许的 game 参数类型，输入游戏自动转换为可用文件
GameType = Literal['FH3', 'FM7', 'FH4', 'FH5', 'FH6']
def convert_livery(livery_file, target_game: GameType, carid=None):
    if target_game != 'FH6':
        print('当前仅支持将前作涂装转换为FH6格式')
        return

    livery_file = Path(livery_file)

    # 先读取，然后解压涂装文件
    file_data = open(livery_file, 'rb').read()
    unzipped_data = unzip(file_data)

    livery_info = analyze_data(unzipped_data)

    # 拼接头尾数据块
    result_data = bytearray(FH6_LIVERY_HEAD + livery_info['decal_data'] + FH6_LIVERY_TAIL)

    # 寻找新数据的gyvl和yrvl位置
    gyvl_pos_new = result_data.find(b'gyvl')
    yrvl_pos_new = result_data.find(b'yrvl', gyvl_pos_new)

    # 计算新区间的大小（包含 gyvl，不含 yrvl），并修改块大小数据
    section_size = yrvl_pos_new - gyvl_pos_new
    size_bytes = struct.pack('<I', section_size) # 转换为 4 字节的小端序字节序列

    result_data[gyvl_pos_new - 4: gyvl_pos_new] = size_bytes

    # --------- 修改车漆 ---------
    paint_blocks = livery_info['paint_blocks']
    fh6_paint_dict = {
        key: value.copy()
        for key, value in FORZA_PAINT_DIC.items()
    }
    if livery_info['game_version'] in ('FH3', 'FM7'):
        for name in (
                'rim_f_2', 'rim_f_3', 'rim_f_4', 'rim_f_5',
                'rim_r_2', 'rim_r_3', 'rim_r_4', 'rim_r_5',
        ):
            fh6_paint_dict[name][1] = 6

    fh6_paint_blob = b"".join(
        header + b"\x02" + paint_blocks[index].color_and_material
        for header, index in fh6_paint_dict.values()
    )

    insert_pos = len(result_data) - 100
    result_data[insert_pos:insert_pos] = fh6_paint_blob

    # --------- 修改贴花计数 ---------
    result_data[yrvl_pos_new + 4 : yrvl_pos_new + 28] = livery_info['decal_count']

    # --------- 修改carid ---------
    if carid:
        carid_hex = struct.pack("<H", int(carid))
    else:
        carid_hex = unzipped_data[0x10:0x10 + 2]

    result_data[0x10:0x10 + 2] = carid_hex

    # --------- 修改完后保存 ---------
    zipped_data = zipit(result_data) # 将数据压缩回去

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
        livery_file=r"C:\XboxGames\GameSave\pgs\u_2535438049816980_16D460\305\ContainersRoot\Livery_1032_20260720132537\FH5_2533274827334793_1032_7482348485824483329",
        target_game='FH6',
        carid=None
    )