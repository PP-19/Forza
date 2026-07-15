import os
import shutil
from pathlib import Path
from collections import defaultdict


def group_all_by_id(source_dir, target_dir):
    """
    将文件夹内所有含有相同 ID（如 _0251_）的文件，
    不限数量、不限类型，统一分拨到以该 ID 命名的新建文件夹中。
    """
    src_path = Path(source_dir)
    tgt_path = Path(target_dir)

    if not src_path.is_dir():
        print(f"错误：源路径 '{source_dir}' 不是一个有效的文件夹。")
        return

    # 确保目标主文件夹存在
    tgt_path.mkdir(parents=True, exist_ok=True)

    # 1. 第一步：按 ID 分组收集所有的文件路径
    id_groups = defaultdict(list)

    for file_path in src_path.iterdir():
        if file_path.is_file():
            parts = file_path.name.split('_')
            if len(parts) > 1:
                # 提取 ID（例如从 "GLivery_0251_xxx" 中提取出 "_0251_"）
                livery_id = f"_{parts[1]}_"
                id_groups[livery_id].append(file_path)

    print(f"扫描完毕！共发现 {len(id_groups)} 组不同的 ID。开始打包归类...\n")

    moved_count = 0

    # 2. 第二步：直接创建文件夹并移动，不设任何数量和类型门槛
    for livery_id, files in id_groups.items():
        # 提取干净的文件夹名称，例如 "GLivery_0251"
        sample_name = files[0].name
        id_index = sample_name.find(livery_id)
        folder_name = sample_name[:id_index + len(livery_id) - 1]

        # 如果截取异常，退化为使用 ID 命名
        if not folder_name:
            folder_name = f"Livery_{livery_id.strip('_')}"

        # 在目标目录创建专属文件夹
        subfolder_path = tgt_path / folder_name
        subfolder_path.mkdir(exist_ok=True)

        print(f"📁 正在归类 ID 组 [{folder_name}] (共 {len(files)} 个文件):")
        for f in files:
            dest_file_path = subfolder_path / f.name
            try:
                shutil.move(str(f), str(dest_file_path))
                print(f"  -> {f.name}")
                moved_count += 1
            except Exception as e:
                print(f"  ❌ 移动 {f.name} 失败: {e}")
        print("-" * 40)

    print(f"\n全部归类完成！共将 {moved_count} 个文件整理到了 {len(id_groups)} 个文件夹中。")


# --- 使用示例 ---
source_directory = r"E:\forza涂装\待整理\地平线5_base和soulbound"  # 存放杂乱文件的源文件夹
target_directory = r"E:\forza涂装\待整理\新建文件夹 (2)"  # 整理后的目标文件夹

group_all_by_id(source_directory, target_directory)