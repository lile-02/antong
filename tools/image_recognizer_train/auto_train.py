import sys
from pathlib import Path
import time

sys.path.append(str(Path(__file__).parent.parent.parent))

if True:
    from app.AtGameCutter.utils.image_recognition import ImageRecognizer
    from lib.base_serv.log import LOG

    import lib.file_dir_serv.folder_operations as folder_operations

if __name__ == '__main__':
    base_path = Path(__file__).parent
    # 读取要训练的游戏列表
    dataset_path = f"{base_path}\\dataset"

    # 输出目录
    output_path = f"{base_path}\\output"

    # 判断是否存在这个目录，不存在则创建
    if not folder_operations.directory_exists(dataset_path):
        folder_operations.create_directory(dataset_path)
        # 创建范例数据集
        folder_operations.create_directory(
            f"{dataset_path}\\example_game_please_delete")
        folder_operations.create_directory(
            f"{dataset_path}\\example_game\\tag_1")
        folder_operations.create_directory(
            f"{dataset_path}\\example_game\\tag_2")
        raise Exception("Dataset 不存在，已经自动创建。")
    else:
        # 准备训练的游戏列表
        gamelist = folder_operations.list_directory(
            dataset_path, include_files=False)

    if not folder_operations.directory_exists(output_path):
        folder_operations.create_directory(output_path)
    else:
        # 已经训练的游戏列表
        trained_game = folder_operations.list_directory(
            output_path, include_dirs=False, pattern=r"\b\w+\.pt\b")

    # 对比两个列表，找出没有训练的游戏
    # 先创建一个字典
    game_dict = {}
    for i in range(len(gamelist)):
        game_name = folder_operations.extract_filename(gamelist[i], False)
        game_dict[game_name] = gamelist[i]

    # 删除已经训练的游戏
    if trained_game:
        for i in range(len(trained_game)):
            game_name = folder_operations.extract_filename(
                trained_game[i], False)
            if game_name in game_dict:
                LOG.debug(f"{game_name} 已经训练完成，跳过训练。")
                del game_dict[game_name]

    # 开始训练
    for game_name in game_dict:
        game_path = game_dict[game_name]
        try:

            recognizer = ImageRecognizer()
            game_tags = folder_operations.list_directory(
                game_path, include_files=False)
            game_tags = [folder_operations.extract_filename(
                tag, False) for tag in game_tags]

            num_classes = len(game_tags)

            recognizer.create_model(num_classes)

            LOG.debug(f"开始训练 {game_name},标签数：{num_classes}")
            time_start = time.time()
            # TODO 抽离出通用标签 unknow 数据集

            recognizer.train(game_path)

            time_stop = time.time()
            LOG.debug(f"训练 {game_name} 完成，耗时 {time_stop - time_start:.2f} 秒。")

            # 保存模型
            recognizer.save_model(f"{output_path}\\{game_name}.pt")
            # 保存标签
            with open(f"{output_path}\\tags_{game_name}.txt", "w") as f:
                f.write("\n".join(game_tags))
        except Exception as e:
            LOG.error(f"训练 {game_name} 失败：{e}")
            continue
