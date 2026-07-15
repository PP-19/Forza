from pathlib import Path

def rename_files(path):
    # 改成你的目标文件夹路径
    path = Path(path)

    # 遍历文件夹里所有文件
    for file in path.iterdir():
        # 跳过文件夹，只处理文件
        if file.is_file():
            # 新文件名：前缀+原名
            new_name = f"FH4_{file.name}"
            new_path = file.parent / new_name
            file.rename(new_path)
if __name__ == '__main__':
    folder = r"E:\forza修改\LUT滤镜\FH4\cube重命名"
    rename_files(folder)