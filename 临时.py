import os
from pathlib import Path


def rename_livery_files_safe(folder_path):
    """
    安全地将指定文件夹下的前缀统一改成 GLivery_，若发生名称冲突则自动递增序号防止覆盖。
    """
    path = Path(folder_path)
    old_prefixes = ["GarageThumbnail_", "BaseLivery_", "SoulBoundLivery_"]
    new_prefix = "GLivery_"
    count = 0

    if not path.is_dir():
        print(f"错误：路径 '{folder_path}' 不是一个有效的文件夹。")
        return

    for file_path in path.iterdir():
        if file_path.is_file():
            old_name = file_path.name

            for prefix in old_prefixes:
                if old_name.startswith(prefix):
                    # 1. 生成理想中的新文件名
                    new_name = old_name.replace(prefix, new_prefix, 1)
                    new_file_path = path / new_name

                    # 2. 核心防撞车逻辑：如果文件已存在，且不是它自己（处理大小写不敏感系统的情况）
                    if new_file_path.exists() and file_path.resolve() != new_file_path.resolve():
                        # 拆分文件名和后缀，比如 "GLivery_1_123" 和 ".png"
                        stem = new_file_path.stem
                        suffix = new_file_path.suffix

                        counter = 1
                        # 循环尝试，直到找到一个不存在的名字，比如 "GLivery_1_123_1.png"
                        while new_file_path.exists():
                            alt_name = f"{stem}_{counter}{suffix}"
                            new_file_path = path / alt_name
                            counter += 1

                        new_name = new_file_path.name

                    # 3. 执行重命名
                    try:
                        file_path.rename(new_file_path)
                        if new_name == old_name.replace(prefix, new_prefix, 1):
                            print(f"已重命名: {old_name} -> {new_name}")
                        else:
                            print(f"⚠️ 检测到命名冲突！已自动加尾缀: {old_name} -> {new_name}")
                        count += 1
                    except Exception as e:
                        print(f"重命名文件 {old_name} 失败，原因: {e}")

                    break

    print(f"\n处理完成！共成功重命名了 {count} 个文件。")


# --- 使用示例 ---
folder_to_process = r"E:\forza涂装\待整理\地平线5_base和soulbound"
rename_livery_files_safe(folder_to_process)