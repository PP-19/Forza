import shutil
from pathlib import Path

def move_livery_files(src_folder, dst_folder):
    src = Path(src_folder)
    dst = Path(dst_folder)

    # 创建目标文件夹（不存在就创建）
    dst.mkdir(parents=True, exist_ok=True)

    # 匹配两种前缀
    patterns = ["BaseLivery*", "SoulBoundLivery*"]

    moved_count = 0

    for pattern in patterns:
        for file in src.rglob(pattern):  # 递归查找
            if file.is_file():
                target = dst / file.name

                # 如果目标文件已存在，避免覆盖
                if target.exists():
                    stem = target.stem
                    suffix = target.suffix
                    i = 1
                    while True:
                        new_name = f"{stem}_{i}{suffix}"
                        new_target = dst / new_name
                        if not new_target.exists():
                            target = new_target
                            break
                        i += 1

                shutil.move(str(file), str(target))
                moved_count += 1
                print(f"已移动: {file} -> {target}")

    print(f"\n完成，共移动 {moved_count} 个文件")


if __name__ == "__main__":
    src_folder = r"E:\forza涂装\2535438049816980 - 副本"
    dst_folder = r"E:\forza涂装\地平线5-base和soulbound"

    move_livery_files(src_folder, dst_folder)