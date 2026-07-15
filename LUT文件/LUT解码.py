import struct
from pathlib import Path

# ── 修改这两行路径 ──────────────────────────────────────
# INPUT_LUT  = r"C:\Users\你的用户名\Desktop\Default.lut"
# OUTPUT_CUBE = r"C:\Users\你的用户名\Desktop\Default.cube"
# ────────────────────────────────────────────────────────

def convert_to_cube(path):
    path = Path(path)
    with open(path, "rb") as f:
        data = f.read()

    # 解析文件头
    unknown, grid_size, max_val = struct.unpack_from("<iif", data, 0)

    print(f"网格尺寸: {grid_size}x{grid_size}x{grid_size}")
    print(f"条目数:   {grid_size ** 3}")

    # 1. 先把所有原始数据读出来，同时找出真正的最大值
    raw_entries = []
    max_channel_val = 0  # 用来记录所有通道里的最大值

    for i in range(grid_size ** 3):
        offset = 12 + i * 8
        r, g, b, _ = struct.unpack_from("<HHHH", data, offset)
        raw_entries.append((r, g, b))

        # 动态更新最大值
        max_channel_val = max(max_channel_val, r, g, b)

    # 2. 安全保护：如果最大值是 0（全黑文件），或者 grid_size 异常，直接跳过
    if max_channel_val == 0:
        print(f"⚠️ 警告: {path.name} 的有效色彩最大值为 0，已跳过该文件。")
        return

    print(f"数值范围: 0 ~ {max_channel_val}")

    # 3. 归一化到 0.0~1.0
    table = []
    for r, g, b in raw_entries:
        table.append((r / max_channel_val, g / max_channel_val, b / max_channel_val))

    # 写出 .cube
    title = path.stem
    output_path = path.parent / 'cube' /f'{title}.cube'
    output_path.parent.mkdir(exist_ok=True, parents=True)

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(f'TITLE "{title}"\n')
        f.write(f"LUT_3D_SIZE {grid_size}\n")
        f.write("DOMAIN_MIN 0.0 0.0 0.0\n")
        f.write("DOMAIN_MAX 1.0 1.0 1.0\n\n")
        for r, g, b in table:
            f.write(f"{r:.6f} {g:.6f} {b:.6f}\n")

    print(f"完成！已保存到: {output_path}")

if __name__ == '__main__':
    # lut_file = r"E:\forza修改\LUT滤镜\FH5\Default.lut"
    # convert_to_cube(lut_file)
    folder = r"E:\forza修改\LUT滤镜\FH4"
    file_list = [str(file) for file in Path(folder).rglob("*") if file.is_file()]
    for file in file_list:
        convert_to_cube(file)