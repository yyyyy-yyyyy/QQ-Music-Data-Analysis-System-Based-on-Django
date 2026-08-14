"""
清除所有系统数据
"""
import os
import sys
import django

# 添加 backend 目录到 Python 路径
data_alive = True
current_dir = os.path.dirname(os.path.abspath(__file__))
backend_dir = os.path.dirname(current_dir)
sys.path.insert(0, backend_dir)

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'spiderscope.settings')
django.setup()

from core.models import (
    QQMusicComment,
    HotSongRanking, NewSongRanking, RisingSongRanking, PopularIndexRanking,
    DailyHotRecord, SongSentimentStats,
    SingerInfo
)

print("=" * 50)
print("清除所有系统数据")
print("=" * 50)

# 四大榜单数据
for model_cls, name in [
    (HotSongRanking, "热歌榜"),
    (NewSongRanking, "新歌榜"),
    (RisingSongRanking, "网络歌曲榜"),
    (PopularIndexRanking, "影视金曲榜"),
]:
    count = model_cls.objects.count()
    model_cls.objects.all().delete()
    print(f"已清除{name}数据：{count} 条")

# 歌手数据
count = SingerInfo.objects.count()
SingerInfo.objects.all().delete()
print(f"已清除歌手信息数据：{count} 条")

# 评论数据
count = QQMusicComment.objects.count()
QQMusicComment.objects.all().delete()
print(f"已清除评论数据：{count} 条")

# 热度分析数据
count = DailyHotRecord.objects.count()
DailyHotRecord.objects.all().delete()
print(f"已清除每日热点记录数据：{count} 条")

# 情感分析数据
count = SongSentimentStats.objects.count()
SongSentimentStats.objects.all().delete()
print(f"已清除歌曲情感统计数据：{count} 条")

print("\n" + "=" * 50)
print("所有系统数据清除完成！")
print("=" * 50)
