import matplotlib.pyplot as plt

plt.rcParams['font.family'] = 'Malgun Gothic'
plt.rcParams['axes.unicode_minus'] = False

keywords = ['퍼시스', '퍼시스책상', 'FURSYS', '퍼시스의자', '퍼시스\n회의테이블', '퍼시스\n캐비닛']
yesterday = [2590, 2050, 1570, 1590, 1060, 1400]
today = [4070, 3460, 2310, 1930, 1000, 1330]

x = range(len(keywords))
width = 0.35

fig, ax = plt.subplots(figsize=(9, 4.4), dpi=200)

rects1 = ax.bar([i - width/2 for i in x], yesterday, width, label='어제 기준 입찰가 (10/14)', color='#adb5bd', edgecolor='none')
rects2 = ax.bar([i + width/2 for i in x], today, width, label='오늘 시장가 (10/15)', color='#1F4E79', edgecolor='none')

ax.set_ylabel('입찰단가 (원)', fontsize=11, fontweight='bold', color='#4b5563')
ax.set_xticks(list(x))
ax.set_xticklabels(keywords, fontsize=11, fontweight='bold', color='#111827')
ax.legend(loc='upper right', frameon=True, fontsize=10)
ax.grid(axis='y', linestyle='--', alpha=0.5)
ax.set_axisbelow(True)

for rect in rects1:
    h = rect.get_height()
    ax.annotate(f'{h:,}원', xy=(rect.get_x() + rect.get_width()/2, h),
                xytext=(0, 3), textcoords='offset points', ha='center', va='bottom', fontsize=9, color='#495057')

for rect in rects2:
    h = rect.get_height()
    ax.annotate(f'{h:,}원', xy=(rect.get_x() + rect.get_width()/2, h),
                xytext=(0, 3), textcoords='offset points', ha='center', va='bottom', fontsize=9.5, fontweight='bold', color='#1F4E79')

ax.set_ylim(0, 4700)
plt.tight_layout()

img_path = r'd:\Antigravity\ads_statistics\issues\bid_comparison_chart.png'
plt.savefig(img_path, dpi=200)
print('SUCCESS:', img_path)
