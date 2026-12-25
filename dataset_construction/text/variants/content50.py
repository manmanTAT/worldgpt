"""Fifty scene-matched text sets, shared by the two requested dataset branches."""
import re,json,pathlib,functools
from catalog_content import content as base_content
NAMES='青禾 松风 听雨 云间 南山 北巷 清泉 山月 竹里 春山 秋实 晨光 暖阳 青石 梧桐 白露 花间 望舒 溪桥 归云 向晴 拾光 如初 知味 四时 远山 南风 星河 小满 长乐 安和 平川 东篱 西窗 云溪 清和 木棉 海棠 荷风 兰庭 柳岸 湖畔 榆树 杏林 锦里 银杏 芳草 晴川 瑞丰 丰禾'.split()
NAMES.append('和光')
MAIN={
'laundry':('service_menu','洗衣'), 'bookshop':('legacy_0','书屋'), 'home_dining':('legacy_0','家常菜单'), 'office':('legacy_0','工作安排'), 'kitchen':('legacy_0','备餐记录'),
'0137_wide':('title','印坊'),'0137_narrow':('title','印坊'),'0040_0000':('class_name','班'),
'noodle_shop':('shop_sign','面馆'),'hardware_shop':('shop_sign','五金'),'fruit_stall':('shop_sign','鲜果'),'repair_kiosk':('shop_sign','修鞋'),
'text_tea_shop':('shop_name','茶铺'),'text_convenience_store':('shop_name','便利店'),'text_pharmacy':('pharmacy_name','药房'),'text_barbershop':('barber_name','理发'),
'text_bakery':('bakery_name','烘焙'),'text_print_shop':('printing_services','图文'),'text_bus_shelter':('stop_name','路站'),'text_cinema_foyer':('movie_poster_1','放映室'),
'text_community_board':('community_heading','社区'),'text_parcel_station':('station_name','驿站'),
'text2_market_hall':('market_wayfinding','菜场'),'text2_metro_concourse':('station_direction','站'),'text2_parking_lobby':('parking_tariff','停车场'),
'text2_construction_gate':('gate_name','施工现场'),'text2_park_trailhead':('park_entrance','公园'),'text2_exhibition_booth':('brand_backdrop','影像展'),
'text2_fitness_studio':('gym_brand','健身'),'text2_clinic_waiting':('clinic_department','社区门诊'),'text2_coffee_cart_plaza':('coffee_cart_brand','咖啡'),
'text2_museum_gallery':('exhibition_title','旧物展'),'interior_tea_room':('main','茶室'),'interior_pottery_studio':('course','陶坊'),
'interior_watch_repair':('counter_services','修表'),'interior_photo_studio':('main','照相馆'),'interior_music_classroom':('main','音乐课'),
'interior_guesthouse_reception':('front_desk','客栈'),'interior_florist_workshop':('main','花房'),'interior_study_classroom':('main','学习班'),
'interior_staff_breakroom':('main','值日安排'),'interior_antique_showroom':('main','古玩')}
DISHES=['番茄炒蛋','香菇青菜','清蒸豆腐','土豆炖肉','冬瓜虾仁','红烧茄子','葱香鸡蛋','南瓜蒸肉','萝卜炖牛肉','菌菇鸡汤']
PERSONS='小林 小周 小陈 小王 小李 小赵 小吴 小郑 小杨 小孙'.split()
MAIN.update({'full_0001':('main','小学'),'full_0002':('main','路站'),'full_0003':('main','面包坊'),'full_0004':('main','五金'),
 'full_0005':('main','理发'),'full_0007':('main','公园'),'full_0009':('main','社区门诊'),
 'full_0132':('TEXT 门头','共享菜园'),'full_0146':('TEXT 主招牌','气象角')})
MAIN.update({'0137_narrow':('title','印艺工坊'),'full_0002':('main','路口站'),'full_0004':('main','五金工具店'),'full_0005':('main','理发工作室'),'full_0007':('main','生态公园'),'full_0009':('main','卫生服务站')})
MAIN['kitchen']=('kitchen_notice','备餐记录')
MAIN['home_dining']=('home_menu','家常菜单')
MAIN['office']=('office_schedule','工作安排')
MAIN['bookshop']=('book_display','书屋')
def content(scene,slot,t):
    assert 0<=t<51
    sid=slot['id'];name=NAMES[t];primary,suffix=MAIN[scene]
    if scene.startswith('full_'):
        if sid==primary:return name+suffix
        text=slot.get('original_text','').replace('\\n','\n')
        if not text:return name+suffix
        text=re.sub(r'(\d+)(?=元)',lambda m:str(int(m[1])+t%5),text)
        if scene=='full_0146' and '温度数值' in sid:return f'最高\n{25+t%7}度\n最低\n{15+t%7}度\n现在\n{20+t%7}度'
        return text
    text=base_content(scene,slot,t)
    if scene=='text2_market_hall' and sid.startswith('produce_price_'):
        j=int(sid.rsplit('_',1)[1]);item=['红薯','洋葱','青柠','柠檬','梨'][j];price=[3,2,6,5,4][j]+(t%17)*.1
        return ['','新到','鲜选'][t//17]+f'{item}\n{price:g}元/斤'
    if scene=='text2_market_hall' and sid.startswith('vendor_header_'):return NAMES[(t+7*int(sid[-1]))%51]+'果蔬摊'
    if scene=='text2_market_hall' and sid=='market_price_notice':return '今日鲜选\n红薯 '+f'{3+t%17*.1:g}'+'元/斤\n洋葱 '+f'{2+t%17*.1:g}'+'元/斤\n明码标价 过秤售卖'
    if scene=='text_bakery' and sid.startswith('pastry_price_'):
        j=int(sid.rsplit('_',1)[1]);return ['','现烤','手作'][t//17]+['牛角包','胡萝卜蛋糕','汉堡餐包'][j]+f'\n{[8,12,6][j]+t%17*.2:g}元'
    if scene=='text_bakery' and sid=='bread_today':return '今日出炉\n牛角包 '+f'{8+t%17*.2:g}'+'元\n胡萝卜蛋糕 '+f'{12+t%17*.2:g}'+'元\n汉堡餐包 '+f'{6+t%17*.2:g}'+'元'
    if scene=='text_convenience_store' and sid.startswith('shelf_strip_'):return ['常温食品','包装食品','方便食品'][t%3]
    if scene=='text_cinema_foyer' and sid in ['movie_poster_2','movie_poster_3']:
        titles='归途的灯 旧城日记 风中的信 山海之间 春天来客 远方的家 南方小镇 夏日故事 雨停以后 星空之下 窗前的树 河畔人家 冬日暖阳 晨光初见 旅人的歌 山间小路 海边的风 花开的早晨 老街茶馆 午后的猫 月下归人 雪落无声 听见春天 桥边故事 一封家书 迟来的约定 城南往事 秋日来信 小院四季 追风少年 灯火人间 夏夜微光 云上的家 昨日重逢 慢慢长大 去看大海 父亲的车站 母亲的花园 屋顶上的星 远山回声 城里的月亮 田野之歌 小镇邮局 一路向南 留住时光 红叶飘落 想念的味道 河流与我们 黄昏的约会 清晨六点 再见故乡'.split()
        assert len(titles)==51 and len(set(titles))==51
        offset=3 if sid.endswith('2') else 8
        return titles[(t+offset)%len(titles)]+'\n'+('周六下午两点' if sid.endswith('2') else '周日下午四点')+'\n'+('温暖故事 轻声欣赏' if sid.endswith('2') else '光影相伴 欢迎入座')
    # Corresponding labels continue to describe the visible products, never a random category.
    if scene=='fruit_stall' and sid.endswith('_price'):
        item={'apple_price':'苹果','pear_price':'梨','banana_price':'香蕉'}[sid];price={'apple_price':5,'pear_price':4,'banana_price':3}[sid]+(t%17)*.1
        return ['','新到','鲜选'][t//17]+f'{item}\n{price:g}元/斤'
    if scene=='0040_0000':
        if sid=='class_name':return '一二三四五六'[t//9]+'年'+'一二三四五六七八九'[t%9]+'班'
        if sid.endswith('_name'):return PERSONS[(t+sum(map(ord,sid)))%10]
        return text
    if sid==primary:
        if scene=='bookshop':return name+'书屋\n本周推荐\n'+['文学随笔','历史故事','生活手记','旅行见闻','自然笔记'][t%5]+'\n欢迎翻阅'
        if scene=='home_dining':return f'今日家常菜\n{DISHES[t%10]}\n{DISHES[(t//10+3)%10]}\n'+['少盐清淡','按时吃饭','饭后收拾','餐具归位','珍惜粮食'][t//10%5]
        if scene=='office':return f'{11+t//28}月{t%28+1}日安排\n'+['整理资料','项目讨论','进度核对','图纸复核','周会准备'][t%5]+'\n负责人 '+PERSONS[t%10]
        if scene=='kitchen':return f'今日备餐\n{t%12+1}号桌\n{DISHES[t%10]}\n'+['少盐','不加葱','不加辣','堂食','打包'][t//10%5]+'\n操作前先洗手'
        if scene=='interior_staff_breakroom':return f'{11+t//28}月{t%28+1}日值日\n'+PERSONS[t%10]+'负责清洁\n用后清洗 随手归位'
        if scene=='laundry':return f'{name}洗衣\n服务价目\n洗衣 {18+t%6}元\n烘干 {8+t%5}元\n先扫码 后投衣\n深浅衣物分开洗'
        if scene=='interior_tea_room':return f'{name}茶室\n今日茶单\n雨前龙井 {26+t%7}元\n清香乌龙 {30+t%6}元\n茉莉花茶 {24+t%5}元\n十点至晚八点\n一人一盏 现泡现饮'
        if scene=='text2_parking_lobby':return f'{name}停车场\n首小时 {3+t%4}元\n每小时 {2+t%3}元\n先缴费 后离场'
        if scene=='text_cinema_foyer':return name+'小剧场\n'+['山间来信','雨后晴天','旧巷故事','春日来客','远方的风'][t%5]+'\n今晚七点'
        if scene=='interior_pottery_studio':return name+'陶坊\n'+['周六拉坯课','周日手捏课','周三修坯课','周五上釉课','周二陶艺课'][t%5]+'\n下午两点'
        if scene=='interior_watch_repair':return name+f'修表\n换电池 {18+t%8}元\n换表带 {28+t%9}元'
        return name+suffix
    # Price and schedule variants retain the original scene-specific items and units.
    text=re.sub(r'(\d+)(?=元)',lambda m:str(int(m[1])+(t//2)%5),text)
    if t>1:
        text=text.replace('周六',['周六','周日','周三','周五','周二'][t%5])
        text=text.replace('周日',['周日','周六','周四','周二','周五'][t%5])
    if scene.startswith('0137') and sid=='subtitle':text=['手作印记 留住灵感','纸墨之间 记录生活','一色一印 慢慢制作','亲手印出 心中所想','从纸到布 留下故事'][t%5]
    return text

@functools.lru_cache(maxsize=1)
def coverage():
    from paths import FONTS
    return {k:set(v) for k,v in json.loads((FONTS/'coverage.json').read_text()).items()}
def font_family(scene,slot,t):
    text=content(scene,slot,t);short=len(text.replace('\n',''))<=10
    if any(x in scene for x in ['tea','antique','museum','noodle']):pool=['mashanzheng','zhimangxing','longcang','xiaolai']
    elif any(x in scene for x in ['bakery','flower','florist','coffee','pottery','book']):pool=['maiyuan','xiaolai','longcang','zhimangxing']
    else:pool=['xiaolai','longcang','maiyuan','mashanzheng']
    if short and slot.get('height_m',0)>.5 and any(x in scene for x in ['tea','antique','photo']):pool+=['liujianmaocao']
    if slot.get('height_m',1)<.3 or 'price' in slot['id']:pool=['xiaolai','maiyuan','mashanzheng']
    pool=[f for f in pool if all(c.isspace() or ord(c) in coverage()[f] for c in text)]
    assert pool,('No approved handwritten font covers text',scene,slot['id'],text)
    return pool[(t+sum(map(ord,slot['id']))//7)%len(pool)]
