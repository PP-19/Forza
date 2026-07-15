# -*- coding: utf-8 -*-
"""
功能：文件十六进制特征码匹配、数据覆盖替换与动态大小计算
"""

import os
import struct


def modify_files(file_a_path, file_b_path, output_path):
    print("开始处理文件...")

    # 确保输入文件存在
    if not os.path.exists(file_a_path) or not os.path.exists(file_b_path):
        print("错误：文件A或文件B不存在，请检查路径。")
        return

    # 读取文件并转换为字节数组
    with open(file_a_path, 'rb') as f:
        data_a = bytearray(f.read())

    with open(file_b_path, 'rb') as f:
        data_b = bytearray(f.read())

    # =========================================================================
    # 步骤 1: 用文件B的 0x10-0x11 替换文件A的 0x10-0x11
    # =========================================================================
    if len(data_b) > 0x11 and len(data_a) > 0x11:
        data_a[0x10:0x12] = data_b[0x10:0x12]
        print("[完成] 步骤 1：已用文件B的 0x10-0x11 替换文件A对应位置。")
    else:
        print("错误：文件大小不足，无法进行 0x10-0x11 的替换。")
        return

    # =========================================================================
    # 步骤 2: 提取文件B的 gyvl 和第2个 yrvl 之间的数据
    # =========================================================================
    gyvl_sig = b'gyvl'
    yrvl_sig = b'yrvl'

    gyvl_pos_b = data_b.find(gyvl_sig)
    if gyvl_pos_b == -1:
        print("错误：在文件B中未找到 'gyvl' 特征码。")
        return

    yrvl_pos_b = data_b.find(yrvl_sig, gyvl_pos_b)
    if yrvl_pos_b == -1:
        print("错误：在文件B中，'gyvl' 之后未发现 'yrvl'。")
        return

    # 完整提取两者之间的数据（不截断、不修改）
    extracted_data = data_b[gyvl_pos_b + len(gyvl_sig): yrvl_pos_b]
    print(f"[完成] 步骤 2：从文件B提取完整数据，大小为 {len(extracted_data)} 字节。")

    # =========================================================================
    # 步骤 3: 用完整的提取数据去替换文件A中 gyvl 之后的 138 字节区域
    # =========================================================================
    gyvl_pos_a = data_a.find(gyvl_sig)
    if gyvl_pos_a == -1:
        print("错误：在文件A中未找到 'gyvl' 特征码。")
        return

    replace_start_a = gyvl_pos_a + len(gyvl_sig)
    replace_end_a = replace_start_a + 138  # 无论如何，原本属于文件A的这138个字节都将被移出

    if len(data_a) < replace_end_a:
        print("错误：文件A中 'gyvl' 后面的数据不足 138 字节，无法替换。")
        return

    # 直接用提取的完整数据放入该切片。Python 会自动处理由于数据长度不同引起的文件大小变化
    data_a[replace_start_a:replace_end_a] = extracted_data
    print(f"[完成] 步骤 3：已用完整的提取数据替换了文件A原本 138 字节的区域（当前文件大小已动态改变）。")

    # =========================================================================
    # 步骤 4: 重新计算文件A从 gyvl 到第2个 yrvl 的大小，转小端序替换 0x2F-0x32
    # =========================================================================
    gyvl_pos_a_new = data_a.find(gyvl_sig)
    yrvl_pos_a_new = data_a.find(yrvl_sig, gyvl_pos_a_new)

    if yrvl_pos_a_new == -1:
        print("错误：在替换数据后的文件A中，未找到 'gyvl' 之后的 'yrvl'，无法计算大小。")
        return

    # 计算新区间的大小（包含 gyvl，不含 yrvl）
    # 这个大小已经把文件B提取数据的完整长度包含在内了
    section_size = yrvl_pos_a_new - gyvl_pos_a_new
    print(f"步骤 4 计算：新区间大小为 {section_size} 字节 (16进制: 0x{section_size:X})")

    # 转换为 4 字节的小端序字节序列
    size_bytes = struct.pack('<I', section_size)

    if len(data_a) > 0x32:
        data_a[0x2F:0x33] = size_bytes
        print(
            f"[完成] 步骤 4：已将新大小以小端序格式写入 0x2F-0x32（字节序列: {' '.join(f'{b:02X}' for b in size_bytes)}）。")
    else:
        print("错误：文件A整体长度不足以写入 0x2F-0x32。")
        return

    # =========================================================================
    # 保存结果
    # =========================================================================
    with open(output_path, 'wb') as f:
        f.write(data_a)
    print(f"\n🎉 所有操作成功完成！新文件已保存至: {output_path}")


if __name__ == "__main__":
    FILE_A = r"E:\forza涂装测试\FH6空涂装0247"
    FILE_B = r"E:\forza涂装测试\Livery_1533_20230225152317.C_livery"
    OUTPUT_FILE = r"E:\forza涂装测试\FH6涂装1533"

    # 自动测试桩
    if not os.path.exists(FILE_A) or not os.path.exists(FILE_B):
        print("未检测到输入文件，正在生成测试用的模拟数据...")
        with open(FILE_A, 'wb') as f:
            f.write(b'\x00' * 16 + b'\xAA\xBB' + b'\x00' * 30 + b'gyvl' + b'A' * 138 + b'yrvl' + b'\x00' * 20)
        with open(FILE_B, 'wb') as f:
            # 文件B提取出来的数据只有 21 字节，将会直接替换掉A中的138字节，导致A总大小减少117字节
            f.write(b'\x00' * 16 + b'\x11\x22' + b'\x00' * 10 + b'gyvl' + b'HELLO_WORLD_123456789' + b'yrvl')

    modify_files(FILE_A, FILE_B, OUTPUT_FILE)