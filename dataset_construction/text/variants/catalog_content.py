"""Curated semantic families, never random words from another scene."""
# title alternatives, content alternatives. Additional role overrides keep inscriptions meaningful.
DATA={
'laundry':('洁净洗衣|邻里洗衣','洗衣 20元\n烘干 10元|单洗 18元\n洗烘 28元'),
'bookshop':('巷里书屋|拾光书店','新书上架\n静心阅读|旧书交换\n以书会友'),
'home_dining':('今日家常菜|本周采购','青菜 鸡蛋\n米面 牛奶|番茄 豆腐\n水果 茶叶'),
'office':('工作安排|本周计划','周一例会\n资料归档|项目讨论\n按时交付'),
'kitchen':('今日订单|备餐记录','一桌 面两份\n少盐 不加辣|三桌 菜两份\n打包 不放葱'),
'0137_wide':('青禾印坊|纸上工坊','手作印记\n记录日常|纸墨之间\n留住灵感'),
'0137_narrow':('青禾印坊|纸上工坊','手作印记\n记录日常|纸墨之间\n留住灵感'),
'0040_0000':('勤学善思|乐学笃行','认真读书|用心思考'),
'noodle_shop':('巷口面馆|老张面馆','牛肉面 18元\n鸡蛋面 12元|拌面 16元\n清汤面 10元'),
'hardware_shop':('街坊五金|老陈五金','配钥匙\n修工具|换锁芯\n小修理'),
'fruit_stall':('时令鲜果|果园直送','苹果 5元/斤\n梨 4元/斤|苹果 6元/斤\n梨 5元/斤'),
'repair_kiosk':('修鞋配钥匙|街坊修鞋铺','换鞋底\n修拉链|补鞋面\n配钥匙'),
'text_tea_shop':('青禾茶铺|山间茶饮','茉莉奶茶 12元\n桂花乌龙 15元|红茶拿铁 16元\n柠檬绿茶 12元'),
'text_convenience_store':('邻里小店|巷口便利','每日鲜奶\n日用百货|饮料零食\n随手带走'),
'text_pharmacy':('安心药房|康宁药店','药师咨询\n每日营业|凭方取药\n有序等候'),
'text_barbershop':('巷口理发|青石理发店','剪发 30元\n洗吹 20元|剪发 35元\n洗吹 25元'),
'text_bakery':('麦香烘焙|晨光面包坊','牛角包 8元\n奶香吐司 18元|核桃面包 12元\n黄油餐包 6元'),
'text_print_shop':('纸墨图文|巷口打印','打印 1元/张\n装订 5元/本|复印 1元/张\n证件照 20元'),
'text_bus_shelter':('青石路站|梧桐街站','往文化广场\n首班六点|往南湖公园\n末班九点'),
'text_cinema_foyer':('周末小剧场|光影放映室','今晚七点\n夏日来信|周六两点\n山间小路'),
'text_community_board':('青禾社区|梧桐邻里','周六读书会\n欢迎参加|周日旧物交换\n邻里互助'),
'text_parcel_station':('街坊驿站|巷口快递','凭码取件\n当面核对|先查编号\n按序领取'),
'text2_market_hall':('邻里菜场|清晨鲜市','青菜 3元/斤\n萝卜 2元/斤|番茄 4元/斤\n土豆 3元/斤'),
'text2_metro_concourse':('青禾站|南湖站','往文化广场\n一号出口|往城市书院\n二号出口'),
'text2_parking_lobby':('停车缴费|自助缴费','先缴费 后离场\n出口向右|请记好车位\n按序通行'),
'text2_construction_gate':('施工入口|项目现场','佩戴安全帽\n闲人止步|车辆慢行\n注意安全'),
'text2_park_trailhead':('南湖步道|松林小径','沿步道游览\n请勿采摘|带走垃圾\n爱护草木'),
'text2_exhibition_booth':('旧影新生|影像记忆','老相机展\n欢迎交流|光学器物展\n记录时代'),
'text2_fitness_studio':('邻里健身|晨光训练馆','周二拉伸\n周四基础训练|周三体能\n周六舒展'),
'text2_clinic_waiting':('社区门诊|邻里诊所','先登记 后候诊\n请有序等候|预约后到诊\n咨询请到前台'),
'text2_coffee_cart_plaza':('街角咖啡|慢慢咖啡','美式 15元\n拿铁 20元|冷萃 18元\n燕麦拿铁 22元'),
'text2_museum_gallery':('器物与时光|手作的记忆','木器 铜器\n日常的温度|岁月留痕\n匠心传承'),
'interior_tea_room':('松风茶室|听雨茶舍','龙井 28元\n乌龙 32元|白茶 30元\n普洱 35元'),
'interior_pottery_studio':('泥与火|慢作陶坊','周六拉坯课\n下午两点|周日手捏课\n上午十点'),
'interior_watch_repair':('老陈修表|时光修表铺','换电池 20元\n换表带 30元|清洗保养\n凭单取表'),
'interior_photo_studio':('巷里照相馆|光影小屋','证件照 30元\n人像照 80元|全家福 120元\n修片另询'),
'interior_music_classroom':('弦音小课堂|邻里音乐课','周三弹唱\n周六基础课|周二节奏课\n周日合奏'),
'interior_guesthouse_reception':('山间小住|听雨客栈','早餐七点半\n退房十二点|早餐八点\n入住请登记'),
'interior_florist_workshop':('青禾花房|四季花坊','绿植养护\n少量勤浇|花艺体验\n周六两点'),
'interior_study_classroom':('社区学习班|邻里读书课','周二阅读\n周四书写|周三写作\n周六交流'),
'interior_staff_breakroom':('茶水间公约|休息一下','用后清洗\n随手归位|节约用水\n保持整洁'),
'interior_antique_showroom':('旧物有声|岁月藏珍','木雕 铜器\n请勿触摸|匠心手作\n轻声参观'),
}
OVERRIDES={
'laundry':{'service_menu':['洁净洗衣\n服务价目\n洗衣 20元\n烘干 10元\n先扫码 后投衣\n深浅衣物分开洗','邻里洗衣\n洗护指南\n单洗 18元\n洗烘 28元\n请先检查衣袋\n洗完及时取衣']},
'interior_tea_room':{'main':['松风茶室\n今日茶单\n雨前龙井 28元\n清香乌龙 32元\n茉莉花茶 26元\n十点至晚八点\n一人一盏 现泡现饮','听雨茶舍\n今日茶单\n高山白茶 30元\n陈年普洱 35元\n桂花乌龙 32元\n上午十点开门\n茶香慢品 不催不赶'],
'tea_origin':['茶从山中来\n雨前龙井\n清香回甘\n一杯好茶 慢慢喝','茶有四时味\n陈年普洱\n温润醇厚\n以茶会友 静坐片刻']},
'interior_pottery_studio':{'main':['待烧区\n轻拿轻放','晾干后入窑\n请勿触碰']},
'interior_watch_repair':{'main':['凭单取表\n当面验收','修好后通知\n请妥善保管凭单'],'notice':['取件请带凭单','旧件当面交还']},
'interior_photo_studio':{'studio_rules':['背景纸勿踩脏\n器材轻拿轻放','拍摄后归位\n请先预约']},
'interior_music_classroom':{'practice':['慢练 稳拍','听音 合奏']},
'interior_guesthouse_reception':{'room_direction':['客房向右','楼上客房']},
'interior_florist_workshop':{'class':['周六插花课\n下午两点','周日绿植课\n上午十点']},
'interior_staff_breakroom':{'appliance':['用后断电','热水小心烫手']},
'text_tea_shop':{'counter_ordering':['点单在此\n取餐靠右','先点单 后取茶'],'canister_label_0.65':['茉莉','龙井'],'canister_label_1.3':['乌龙','白茶'],'canister_label_1.95':['红茶','普洱']},
'noodle_shop':{'handmade':['手工','现做'],'self_service':['自取','自助'],'repair_sign':['修车','补胎']},
'fruit_stall':{'apple_price':['苹果\n5元/斤','苹果\n6元/斤'],'pear_price':['梨\n4元/斤','梨\n5元/斤'],'banana_price':['香蕉\n3元/斤','香蕉\n4元/斤']},
'repair_kiosk':{'pickup_note':['凭单取鞋','当面验收']},
'hardware_shop':{'caution':['小心用电','注意安全']},
}
WORKSHOP={'title':['青禾印坊','纸上工坊'],'subtitle':['手作印记 留住灵感','纸墨之间 记录生活'],'plate_making':['制版台','晒版区'],'inking':['上墨台','调墨台'],'drying':['晾干架','待干区'],'ink_storage':['颜料分类','墨色收纳'],'instructions':['轻压均匀\n保持通风','用后清洗\n工具归位'],'print_wall':['作品墙','手作展'],'activities':['今日体验\n帆布袋\n明信片','周末活动\n海报\n手作卡'],'tagline':['把创意带回家','留下手作的温度']}
def content(scene,slot,t):
    idx=t%2;sid=slot['id'];role=slot.get('role','');title,body=[x.split('|')[idx] for x in DATA[scene]]
    if sid in OVERRIDES.get(scene,{}):return OVERRIDES[scene][sid][idx]
    if scene.startswith('0137_') and sid in WORKSHOP:return WORKSHOP[sid][idx]
    if scene=='0040_0000':
        old=slot.get('original_text','');replacements={'好好学习':['勤学善思','认真读书'],'天天向上':['乐学笃行','天天进步'],'三年二班':['三年一班','三年三班'],'语文':['阅读','写字'],'数学':['算术','计算'],'英语':['英语','口语'],'音乐':['合唱','乐理'],'体育':['体能','球类'],'美术':['绘画','手工'],'科学':['自然','科学'],'劳动':['劳动','实践'],'班会':['班会','交流'],'李明':['王平','陈阳']}
        if old in replacements:return replacements[old][idx]
        return old.replace('今日','本周').replace('欢迎来到','一起学习') if idx else old.replace('今日','当日').replace('欢迎来到','快乐学习')
    if 'locker_number' in sid:return str(100+t*100+sum(map(ord,sid))%90)
    if 'produce_price' in sid:return ['青菜\n3元/斤','番茄\n4元/斤','土豆\n3元/斤'][(sum(map(ord,sid))+t)%3]
    if 'pastry_price' in sid:return ['餐包\n6元','牛角包\n8元','吐司\n18元'][(sum(map(ord,sid))+t)%3]
    if 'shelf_strip' in sid:return ['饮料','零食','日用品'][(sum(map(ord,sid))+t)%3]
    if 'consulting_room_' in sid:return ['咨询室','诊室一'][idx]
    if sid.startswith('label_') or 'exhibit_caption' in sid or 'product_description' in sid:
        obj=sid.lower();kind='铜器' if 'brass' in obj or 'bronze' in obj else '木雕' if 'wood' in obj else '老相机' if 'camera' in obj else '藏品'
        return kind+'\n'+('手作留痕' if idx else '岁月印记')
    title_words=['name','brand','title','heading','entrance','shop_sign','front_desk','printing_services','station_direction','clinic_department','community_heading']
    if any(x in sid for x in title_words):return title
    if scene=='interior_tea_room' and sid=='main':return title+'\n'+body
    if scene in ['home_dining','kitchen','office']:return body
    if slot.get('width_m',1)/slot.get('height_m',1)>5:return title
    if slot.get('height_m',1)<.22:return body.split('\n')[idx%len(body.split('\n'))]
    return body

def font_family(scene,slot,t):
    formal=any(x in scene for x in ['clinic','pharmacy','metro','construction','parking','bus','kitchen','office'])
    if formal or slot['height_m']<.48 or 'price' in slot['id']:return 'mashanzheng'
    if scene=='fruit_stall':return ['mashanzheng','zhimangxing'][t%2]
    if any(x in scene for x in ['tea','antique','museum']):return ['zhimangxing','mashanzheng','longcang'][t%3]
    if any(x in scene for x in ['florist','pottery','photo','book']):return ['longcang','zhimangxing'][t%2]
    return ['mashanzheng','longcang'][t%2]
