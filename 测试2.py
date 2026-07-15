from pathlib import Path
import shutil

def copy_deepest_dirs_to_target(source_dir, target_dir):
    """
    使用 pathlib 将 source_dir 下所有最末级的子文件夹，【复制】到指定的 target_dir 内。
    """
    source_path = Path(source_dir).resolve()
    target_path = Path(target_dir).resolve()

    # 如果目标文件夹不存在，先创建
    target_path.mkdir(parents=True, exist_ok=True)

    # 1. 找出所有最末级的子文件夹
    deepest_dirs = []

    for p in source_path.rglob("*"):
        if p.is_dir():
            # 检查该目录下是否还包含子目录。如果没有任何子目录，它就是最末级
            has_subdirs = any(child.is_dir() for child in p.iterdir())

            if not has_subdirs:
                # 排除目标文件夹本身，防止死循环
                if p.is_relative_to(target_path) if hasattr(p, 'is_relative_to') else str(p).startswith(str(target_path)):
                    continue
                deepest_dirs.append(p)

    # 2. 开始复制
    for dir_to_copy in deepest_dirs:
        base_name = dir_to_copy.name
        destination = target_path / base_name

        # 3. 处理重名冲突
        counter = 1
        original_base_name = base_name
        while destination.exists():
            base_name = f"{original_base_name}_{counter}"
            destination = target_path / base_name
            counter += 1

        # 4. 执行复制 (将 shutil.move 改为了 shutil.copytree)
        try:
            # shutil.copytree 会自动复制文件夹里的所有子文件和权限
            shutil.copytree(str(dir_to_copy), str(destination))
            print(f"✅ 已成功复制: {dir_to_copy.name} -> {destination}")
        except Exception as e:
            print(f"❌ 复制失败 {dir_to_copy}: {e}")

if __name__ == "__main__":
    source_folder = r"E:\forza涂装\待整理\地平线4未知存档"
    target_folder = r"E:\forza涂装\待整理\新建文件夹"
    copy_deepest_dirs_to_target(source_folder, target_folder)