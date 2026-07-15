import zlib,struct,pathlib,shutil
from win32com.client import Dispatch

# 适用于地平线5及之前
def unlock_livery(filepath,unlock=False):
    # 读取原始文件
    raw = open(filepath, 'rb').read()

    # 读取头部两个uint32
    comp_size = struct.unpack_from('<I', raw, 0)[0]
    decomp_size = struct.unpack_from('<I', raw, 4)[0]
    print(f"压缩大小:   {comp_size}")
    print(f"解压后大小: {decomp_size}")

    # 从偏移8开始解压
    decompressed = bytearray(zlib.decompress(raw[8:]))  # 用bytearray才能修改

    print(f"实际解压大小: {len(decompressed)}")

    # =====解析文件=====
    data = decompressed

    magic = data[0:4].decode('ascii')
    version1 = struct.unpack_from('<I', data, 4)[0]
    version2 = struct.unpack_from('<I', data, 8)[0]
    car_id = struct.unpack_from('<I', data, 0x10)[0]

    print(f"Magic:     {magic}")
    print(f"Version:   {version1}.{version2}")
    print(f"Car ID: {car_id}")

    # 动态扫描 yrvl 块位置
    yrvl_off = None
    for i in range(len(data) - 4):
        if data[i:i + 4] == b'yrvl':
            yrvl_off = i
            break

    if yrvl_off is None:
        raise ValueError("未找到 yrvl 块")

    yrvl_size = struct.unpack_from('<I', data, yrvl_off + 4)[0]
    xuid_off = yrvl_off + 8

    yrvl_tag = data[yrvl_off:yrvl_off + 4].decode('ascii')
    print(f"\nChunk tag:  {yrvl_tag} (found at 0x{yrvl_off:02x})")
    print(f"Chunk size: {yrvl_size}")

    xuid = struct.unpack_from('<Q', data, xuid_off)[0]
    print(f"\nXUID (DEC): {xuid}")
    print(f"XUID (HEX): {xuid:016X}")

    # =====修改，把1.1改为1.0，适用于FM8之前的作品=====
    if unlock:
        print(f"修改前 偏移0x08: {decompressed[0x08]} (version 1.{decompressed[0x08]})")

        decompressed[0x08] = 0x00

        print(f"修改后 偏移0x08: {decompressed[0x08]} (version 1.{decompressed[0x08]})")

        # 重新压缩
        recompressed = zlib.compress(bytes(decompressed), level=6)

        # 重建文件
        new_file = struct.pack('<I', len(recompressed))
        new_file += struct.pack('<I', len(decompressed))
        new_file += recompressed

        # 保存新文件
        open(filepath, 'wb').write(new_file)  # 参数顺序修正
        print(f"\n完成！新文件已保存到: {filepath}")

    # 返回创作者xuid和车辆id
    return {
        'xuid' : xuid,
        'carid' : car_id
    }

# 识别文件类型
def identify_file(filepath):
    """识别文件类型，返回 'livery'、'png'、'header' 或 'unknown'"""
    with open(filepath, 'rb') as f:
        header = f.read(16)

    if len(header) < 4:
        return 'unknown'

    # PNG：固定魔数
    if header[:8] == b'\x89PNG\r\n\x1a\n':
        return 'png'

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

#创建快捷方式
def create_shortcut(target, shortcut_path):
    shell = Dispatch('WScript.Shell')
    shortcut = shell.CreateShortCut(str(shortcut_path))
    shortcut.TargetPath = str(target)
    shortcut.WorkingDirectory = str(target.parent)
    shortcut.save()

# 解锁存档内涂装并归档
def unlock_savefile(savepath,unlock=False):
    savepath = pathlib.Path(savepath)
    # 1.解锁并留下xuid标记
    folders = [f for f in savepath.rglob("*") if f.is_dir()]
    for folder in folders:
        for file in folder.iterdir():
            if file.is_file():
                file_type = identify_file(file)

                if file_type == 'png' and file.suffix != '.png':
                    file = file.rename(file.with_suffix('.png'))

                if file_type == 'livery':
                    carid_x_xuid = unlock_livery(file,unlock=unlock)
                    xuid = carid_x_xuid['xuid']
                    carid = carid_x_xuid['carid']
                    (folder / f"{xuid}.xuid").touch(exist_ok=True)
                    (folder / f"{carid}.carid").touch(exist_ok=True)

    # 2.基于标记文件归档
    folders = [f for f in savepath.rglob("*") if f.is_dir()]
    for folder in folders:
        xuid_files = list(folder.glob('*.xuid'))
        carid_files = list(folder.glob('*.carid'))

        if not (xuid_files and carid_files):
            continue

        xuid = xuid_files[0].stem
        carid = carid_files[0].stem

        dest_folder = savepath / str(xuid) / folder.name
        dest_folder.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(folder, dest_folder, dirs_exist_ok=True)
        shutil.rmtree(folder)

        # 3.创建快捷方式（用新目录）
        dest_png_files = list(dest_folder.glob('*.png'))
        if dest_png_files:
            max_png = max(dest_png_files, key=lambda f: f.stat().st_size)

            shortcut_file = savepath / f"{xuid}_{carid}_{folder.name}.lnk"
            create_shortcut(max_png.resolve(), shortcut_file)


if __name__ == '__main__':
    file_path = r"E:\forza涂装\地平线5-base和soulbound - 副本\0\SoulBoundLivery_0336_20220201024611\SoulBoundLivery_0336_20220201024611.C_livery"

    unlock_livery(file_path,unlock=True)