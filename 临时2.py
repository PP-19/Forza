import os
from pathlib import Path


def clean_orphaned_images(folder_path):
    """
    清理没有对应 .C_livery 或 .header 文件的孤儿图片文件。
    """
    path = Path(folder_path)

    if not path.is_dir():
        print(f"错误：路径 '{folder_path}' 不是一个有效的文件夹。")
        return

    # 支持的图片后缀（可以根据需要增加，如 .jpg, .jpeg）
    image_extensions = {'.png', '.jpg', '.jpeg', '.webp'}

    # 1. 第一步：找出所有有效的 ID 集合
    # 比如从 "GLivery_0247_20221126080851.C_livery" 中提取出 "_0247_"
    valid_ids = set()

    for file_path in path.iterdir():
        if file_path.is_file():
            # 检查是否是 .C_livery 或 .header 文件
            # 这里用 endswith 兼容复合后缀的情况
            if file_path.name.endswith('.C_livery') or file_path.name.endswith('.header'):
                # 尝试用下划线分割文件名来提取 ID
                # 假设格式固定为：前缀_ID_时间戳...
                parts = file_path.name.split('_')
                if len(parts) > 1:
                    # 提取出夹在下划线中间的数字，并前后加上下划线，例如 "_0247_"
                    # 这样匹配更精准，防止 0247 误匹配到 10247
                    livery_id = f"_{parts[1]}_"
                    valid_ids.add(livery_id)

    print(f"扫描完毕，共找到 {len(valid_ids)} 个有效的涂装/车辆 ID。开始检查图片...\n")

    # 2. 第二步：遍历图片文件，检查并删除孤儿图片
    deleted_count = 0
    kept_count = 0

    for file_path in path.iterdir():
        if file_path.is_file():
            # 检查是否为图片文件
            # 考虑到有 .bigThumb.png 这种双后缀，我们统一转成小写拿最后的后缀判断
            if file_path.suffix.lower() in image_extensions:
                file_name = file_path.name

                # 检查这张图片的 ID 是否在有效 ID 集合中
                has_matched_file = False
                for valid_id in valid_ids:
                    if valid_id in file_name:
                        has_matched_file = True
                        break

                # 如果没有找到对应的配对文件，则执行删除
                if not has_matched_file:
                    try:
                        file_path.unlink()  # 删除文件
                        print(f"🗑️ 已删除孤儿图片: {file_name}")
                        deleted_count += 1
                    except Exception as e:
                        print(f"❌ 删除文件 {file_name} 失败，原因: {e}")
                else:
                    kept_count += 1

    print(f"\n清理完成！")
    print(f"保留了 {kept_count} 张有对应文件的图片。")
    print(f"共删除了 {deleted_count} 张孤儿图片。")


# --- 使用示例 ---
folder_to_process = r"E:\forza涂装\待整理\地平线5_base和soulbound"
clean_orphaned_images(folder_to_process)