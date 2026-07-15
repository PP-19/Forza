import os
from pathlib import Path
import shutil


def group_liveries_into_folders(source_dir):
    """
    将文件夹内的文件按涂装前缀分组，每4个文件放入一个独立的子文件夹中
    """
    src_path = Path(source_dir)

    # 支持的4种后缀
    valid_suffixes = [
        '.bigThumb.png',
        '.smallThumb.png',
        '.C_livery',
        '.header'
    ]

    # 统计处理情况
    moved_count = 0
    group_folders_created = set()

    # 遍历文件夹下的所有文件
    for file in src_path.iterdir():
        if not file.is_file():
            continue

        # 检查文件是否属于这4种后缀之一
        matched_suffix = None
        for suffix in valid_suffixes:
            if file.name.endswith(suffix):
                matched_suffix = suffix
                break

        # 如果匹配到了后缀，说明是涂装相关文件
        if matched_suffix:
            # 提取出唯一前缀（例如：Livery_0338_20230301060036）
            prefix = file.name.replace(matched_suffix, '')

            # 在当前目录下，为这一组涂装创建一个独立的子文件夹
            target_folder = src_path / prefix
            target_folder.mkdir(exist_ok=True)
            group_folders_created.add(prefix)

            # 移动文件到目标子文件夹内
            target_file_path = target_folder / file.name
            shutil.move(file, target_file_path)
            moved_count += 1

    print(f"整理完成！")
    print(f"共创建了 {len(group_folders_created)} 个组文件夹")
    print(f"共归类移动了 {moved_count} 个文件")


# ==========================================
# 测试运行
# ==========================================
if __name__ == "__main__":
    # 替换成你存放那堆文件的实际目录
    TARGET_DIRECTORY = r"E:\forza涂装\待整理\地平线5旧归档\拍卖"

    # 运行函数
    group_liveries_into_folders(TARGET_DIRECTORY)