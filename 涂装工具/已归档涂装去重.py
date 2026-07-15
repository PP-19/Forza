import os,hashlib
from  涂装解析 import unzip

# 计算文件md5值，用于比对去重
def get_file_md5(path):
    """计算文件的 MD5 值"""
    hasher = hashlib.md5()
    try:
        with open(path, 'rb') as f:
            while chunk := f.read(8192):
                hasher.update(chunk)
        return hasher.hexdigest()
    except Exception as e:
        print(f"读取文件出错 {path}: {e}")
        return None

# 计算涂装文件统一锁定标志之后的md5值，用于比对去重
def get_md5_without_0x08(path):
    """
    调用 unzip 解压数据，并将解压数据中偏移量 0x08 位置的字节统一置为 0x00，再计算 MD5
    """
    hasher = hashlib.md5()
    try:
        # 1. 调用你的解压函数，获取解压后的字节数据（bytes 类型，只读）
        raw_data = open(path, 'rb').read()
        unzipped_data = unzip(raw_data)

        # 2. 将只读的 bytes 转换为可修改的字节数组 bytearray
        data_mutable = bytearray(unzipped_data)

        # 3. 核心：将偏移量 0x08（即第 9 个字节）的位置，强行统一修改为 0x00
        # 这样不管它原来是 00 还是 01，比对时都一视同仁
        if len(data_mutable) > 8:
            data_mutable[8] = 0x00

            # 4. 写入 hasher 计算最终的 MD5
        hasher.update(data_mutable)
        return hasher.hexdigest()

    except Exception as e:
        print(f"解压或处理偏移 0x08 失败 {path}: {e}")
        return None

# 对已归档的文件进行去重
def clean_duplicate_livery(path):
    # 1. 扫描所有没有后缀的数据文件
    all_files = os.listdir(path)
    data_files = [f for f in all_files if os.path.isfile(os.path.join(path, f)) and '.' not in f]
    print(f"找到 {len(data_files)} 个数据文件。")

    # 2. 收集每个文件的多重特征（严格按照你设想的结构）
    file_features_map = {}

    for filename in data_files:
        file_path = os.path.join(path, filename)

        features = []
        # 严格按索引顺序存放特征：
        features.append(get_file_md5(file_path))  # 对应位置 [0]
        features.append(get_md5_without_0x08(file_path))  # 对应位置 [1]

        # --------------------------------------------------
        # 以后你想加条件3？直接在下面再写一行 append 即可：
        # features.append(os.path.getsize(file_path))     # 自动对应位置 [2]
        # --------------------------------------------------

        file_features_map[filename] = features

    # 3. 核心判定：条件1比条件1，条件2比条件2
    # 我们用一个空字典作为“账本管理中心”，它会根据条件的数量自动动态增长
    # 结构如：{ 0: {特征A: 文件名}, 1: {特征B: 文件名} }
    condition_records = {}
    to_delete = set()  # 用集合存放要删除的文件，自动防重复

    for filename, features in file_features_map.items():
        is_duplicate = False

        # 用 enumerate 拿到当前特征的值（val）以及它所在的位置索引（i）
        for i, val in enumerate(features):
            if val is None:
                continue  # 如果计算失败，跳过这一项的去重比对

            # 【动态建账本】：如果这个位置对应的专属账本还没建立，当场建一个空字典
            if i not in condition_records:
                condition_records[i] = {}

            # 【严格位置比对】：条件 i (比如位置 0) 只能去第 i 个账本里查
            if val in condition_records[i]:
                is_duplicate = True
                matched_file = condition_records[i][val]
                print(f"[命中规则] 文件 {filename} 的条件 {i + 1} 与已保留的 {matched_file} 相同。")
                break  # 命中任意一个条件的重复，直接判定重复，不需要看后续条件了
            else:
                # 如果没重复，在第 i 个账本里登记：这个特征值目前归 filename 所有
                condition_records[i][val] = filename

        if is_duplicate:
            to_delete.add(filename)

    # 4. 执行删除（斩草除根）
    deleted_count = len(to_delete)
    for dup_name in to_delete:
        print(f"-> 正在清理重复涂装: {dup_name} 及其图片")

        # 删除数据文件
        dup_data_path = os.path.join(path, dup_name)
        if os.path.exists(dup_data_path):
            os.remove(dup_data_path)
            print(f"   已删除数据: {dup_name}")

        # 删除对应图片
        possible_extensions = ['.png', '.webp', '.jpg', '.jpeg', '.bmp']
        for ext in possible_extensions:
            dup_img_path = os.path.join(path, f"{dup_name}{ext}")
            if os.path.exists(dup_img_path):
                os.remove(dup_img_path)
                print(f"   已删除图片: {dup_name}{ext}")

    print(f"\n清理完成！共删除了 {deleted_count} 组重复的涂装。")

if __name__ == '__main__':
    folder_path = r"E:\forza涂装\FH5"
    clean_duplicate_livery(folder_path)