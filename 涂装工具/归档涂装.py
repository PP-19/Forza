from snowflake import SnowflakeGenerator
import struct,shutil
from pathlib import Path
from 涂装解析 import unzip,analyze_data

# 识别文件类型
def identify_file(path):
    """识别文件类型，返回 'livery'、'png'、'header' 或 'unknown'"""
    with open(path, 'rb') as f:
        header = f.read(16)

    if len(header) < 4:
        return 'unknown'

    # PNG：固定魔数
    if header[:8] == b'\x89PNG\r\n\x1a\n':
        return 'png'

    # 检查 WebP 幻数 (前4字节为 RIFF，第9-12字节为 WEBP)
    if len(header) >= 12 and header[:4] == b'RIFF' and header[8:12] == b'WEBP':
        return 'webp'

    # header文件：前4字节是小整数(4或6)，后面跟UTF-16LE字符串
    first_uint = struct.unpack_from('<I', header, 0)[0]
    if first_uint in (4, 5, 6):
        str_len = struct.unpack_from('<I', header, 4)[0]
        if 1 <= str_len <= 64:  # 合理的字符串长度
            return 'header'

    # C_livery：前4字节是压缩大小，偏移8是zlib魔数 78 9C
    if len(header) >= 10 and header[8:10] == b'\x78\x9c':
        return 'livery'

    return 'unknown'

# 识别单个涂装文件夹内部，整理出文件地址
def organize_path(path):
    path = Path(path)

    livery_file = None
    img_files = []  # 用来装所有找到的 缩略图 文件

    # 雪花算法给每个涂装文件加一个sfid用于分类
    sfid = str(next(SnowflakeGenerator(1)))

    # === 1. 遍历文件夹，只负责搜集和识别 ===
    for file in path.iterdir():
        if not file.is_file():
            continue

        file_type = identify_file(file)

        if file_type == 'livery':
            livery_file = file
        elif file_type in ('png', 'webp'):
            img_files.append(file)

    # === 2. 严格的前置条件检查 ===
    # 如果没找齐这两个文件（缺少 livery 或 没有任何 png），直接结束
    if (livery_file is None) or (not img_files):
        print(f"停止：文件夹 {path} 内未找齐所需的 涂装 文件和 缩略图 文件。")
        return

    # === 3. 找齐之后，再开始进行处理 ===
    # print(f"检查通过，开始处理文件夹: {path.name}")

    # 3.1 找出最大的 PNG 文件
    # 使用 file.stat().st_size 直接对比文件大小，挑出最大的那一个对象
    biggest_img = max(img_files, key=lambda f: f.stat().st_size)

    # 3.2 解析 livery 文件获取关键 ID
    try:
        raw_data = open(livery_file, 'rb').read()
        unzip_data = unzip(raw_data)
        livery_info = analyze_data(unzip_data)
        xuid = livery_info['xuid']
        carid = livery_info['carid']
        game_version = livery_info['game_version']
    except Exception as e:
        print(f"解析 livery 失败，终止操作: {e}")
        return

    # 3.3 组合新文件名
    base_new_name = f"{game_version}_{xuid}_{carid}_{sfid}"

    # === 4. 执行重命名 ===
    # 重命名最大的缩略图
    real_type = identify_file(biggest_img)
    ext = '.webp' if real_type == 'webp' else '.png'
    new_img_path = biggest_img.with_name(f"{base_new_name}{ext}")
    biggest_img.rename(new_img_path)
    # print(f"缩略图 已更名为: {new_img_path.name}")

    # 重命名 livery 文件自己
    new_livery_path = livery_file.with_name(base_new_name)
    livery_file.rename(new_livery_path)
    # print(f"Livery 已更名为: {new_livery_path.name}")

    # ========================================================
    # 5.直接移走，然后一键轰炸原文件夹
    # ========================================================
    # 1. 构造上级目录（path.parent）的目标路径
    final_png_path = path.parent / new_img_path.name
    final_livery_path = path.parent / new_livery_path.name

    # 2. 移动操作：直接用 rename 扔到上级目录去
    new_img_path.rename(final_png_path)
    new_livery_path.rename(final_livery_path)
    # print(f"成功移至上级目录: {final_png_path.name}")

    # 3. 移走核心文件后，原文件夹里只剩垃圾了，直接整包连根拔除
    shutil.rmtree(path)
    # print(f"已彻底删除原文件夹及冗余文件: {path.name}")


# 归档涂装
def archive_livery(path):
    path = Path(path)

    # 先过滤出所有的子文件夹，方便统计总数
    folders = [f for f in path.iterdir() if f.is_dir()]
    total = len(folders)

    print(f"开始整理，共发现 {total} 个文件夹...")

    # 使用 enumerate 自动生成序号，start=1 表示从 1 开始计数
    for index, folder in enumerate(folders, start=1):
        organize_path(folder)
        print(f" 完成[{index}/{total}]: {folder} ", flush=True)


if __name__ == '__main__':
    folder_path = r"E:\待整理\地平线5_base和soulbound"
    archive_livery(folder_path)