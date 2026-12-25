"""Ten separate text-bearing real-world layouts. No previous scene recipe is invoked."""
from text_scene_support import *

def tea_shop():
    street();daylight();sage=simple('Tea shop sage enamel',(.17,.29,.23),.46)
    shop_shell(6,4.1,3.9,sage,plaster,(-2.55,2.55),2.75)
    slot('shop_name',(0,-.18,3.30),5.05,.68,'奶茶店店名与品牌招牌','painted sign',(.13,.24,.18))
    awning(0,-.20,2.87,5.45,.76,(.72,.66,.46),(.20,.32,.25))
    counter('Tea service counter',0,.68,4.55,.76,1.02,sage)
    slot('counter_ordering',(0,.279,.65),2.15,.31,'点单取餐提示','vinyl panel',(.65,.64,.50),primary=False)
    slot('back_menu',(0,4.065,2.16),3.25,1.12,'饮品分类与价目表','illuminated menu',(.75,.71,.59))
    a_board('street_specials',-2.90,-.82,.78,1.06,'当季饮品与促销',(.035,.065,.048),yaw=7)
    for x in [-1.7,-.9,.1,.8]:
        for y in [.66,.87]:
            cylinder('Takeaway cup',(x,y,1.105),.047,.17,cream)
            cylinder('Cup lid',(x,y,1.195),.049,.014,black)
            tube('Drinking straw',[(x+.01,y,1.20),(x+.01,y,1.40)],.003,black)
    prop('CashRegister_01',1.65,.75,1.025,max_size=.38,yaw=180)
    prop('vintage_electric_kettle',-1.8,3.25,.94,max_size=.30)
    counter('Preparation table',-1.35,3.26,1.8,.65,.94,steel)
    for x in [.65,1.30,1.95]:
        cube('Tea canister',(x-.18,3.08,.95),(x+.18,3.38,1.45),cream,.02)
        slot('canister_label_'+str(x),(x,3.075,1.23),.25,.18,'茶叶品类标签','paper label',(.76,.70,.55),primary=False,frame=False)
    counter('Tea canister bench',1.3,3.25,2.1,.65,.95,oak)
    bench(1.75,-.68,1.25);planter(3.65,-.65,.80)
    canopy_lights(-.15,2.73,[-1.6,1.6])
    return {'label':'街边奶茶店','theme':'饮品店招牌、菜单、促销立牌和取餐说明','start':(3.6,-10.4,2.35),'end':(2.75,-9.8,2.27),'target':(-.10,.55,1.83),'lens':35}

def convenience_store():
    street();daylight();paint=simple('Convenience blue fascia',(.055,.17,.28),.44)
    shop_shell(6.8,5.1,4.0,cream,plaster,(-2.95,2.95),2.82)
    slot('shop_name',(0,-.18,3.32),5.78,.70,'便利店名称','enamel storefront sign',(.09,.24,.35))
    cube('Fascia accent stripe',(-3.1,-.19,2.88),(3.1,-.13,2.97),simple('Warm yellow brand stripe',(.73,.48,.08),.4))
    shopfront_glass(-2.92,-.65,frame=paint);shopfront_glass(.70,2.92,frame=paint);shopfront_glass(-.63,.68,door=True,frame=paint)
    slot('window_promotion',(-1.78,.016,1.56),1.15,1.45,'商品广告与促销海报','paper poster',(.74,.67,.49))
    a_board('daily_offers',3.13,-1.0,.78,1.08,'每日特价与营业信息',(.62,.66,.59),yaw=-10)
    for x in [-1.7,0,1.7]:
        levels=rack('Grocery rear rack',x,4.65,1.45,h=2.40)
        for z in levels:
            for xx in [x-.47,x-.02,x+.43]:prop('long_life_food',xx,4.62,z+.002,max_size=.36,yaw=180)
            slot('shelf_strip_'+str(x)+'_'+str(z),(x,4.44,z-.03),1.30,.075,'货架分类和价格条','paper strip',(.77,.74,.64),primary=False,frame=False)
    for x in [1.30,2.30]:
        levels=rack('Gondola shelf',x,2.6,.80,h=1.70)
        for z in levels[:3]:
            for yy in [2.5,2.72]:prop('plastic_bottle_gallon',x,yy,z+.002,max_size=.23)
    h=counter('Checkout',-1.70,1.3,1.6,.70,.95,paint)
    prop('CashRegister_01',-1.25,1.35,h+.003,max_size=.40,yaw=180)
    prop('plastic_crate_02',-3.55,-.65,.14,max_size=.55)
    for j in range(5):prop('food_apple_01',-3.65+(j%2)*.16,-.74+(j//2)*.12,.41,max_size=.10)
    planter(3.85,.12,.75);canopy_lights(-.12,2.78,[-2,0,2])
    return {'label':'街角便利店','theme':'店招、橱窗广告、促销牌和货架价签','start':(3.7,-11.6,2.4),'end':(2.8,-10.9,2.30),'target':(0,.70,1.87),'lens':35}

def pharmacy():
    street();daylight();green=simple('Pharmacy dark green trim',(.055,.27,.16),.40)
    shop_shell(6.5,4.8,4.05,ceramic[3],plaster,(-2.8,2.8),2.85)
    slot('pharmacy_name',(0,-.18,3.40),4.65,.64,'药店名称与服务定位','lightbox sign',(.70,.75,.67))
    # A three-dimensional pharmacy cross provides context without fake writing.
    glow=emission('Green cross diffuser',(.025,.40,.12),1.4)
    cube('Pharmacy cross vertical',(-3.04,-.25,3.08),(-2.84,-.05,3.72),glow,.018)
    cube('Pharmacy cross horizontal',(-3.26,-.25,3.30),(-2.62,-.05,3.50),glow,.018)
    shopfront_glass(-2.78,-.74,frame=green);shopfront_glass(.74,2.78,frame=green);shopfront_glass(-.72,.72,frame=green,door=True)
    slot('window_health_poster',(-1.74,.016,1.57),1.12,1.42,'健康宣传与药品说明海报','paper poster',(.66,.73,.65))
    slot('service_information',(1.76,.016,1.76),1.15,.94,'药师服务、营业时间与便民信息','printed window panel',(.76,.74,.62))
    levels=rack('Medicines backwall',0,4.38,4.6,h=2.60,mat=cream)
    meds=[simple('Medicine carton '+str(i),c,.72) for i,c in enumerate([(.68,.72,.65),(.64,.72,.72),(.73,.65,.50),(.68,.55,.55)])]
    for row,z in enumerate(levels):
        for i in range(22):
            x=-2.1+i*.19;cube('Medicine packet',(x,4.18,z),(x+.13,4.42,z+.24),meds[(i+row)%4],.002)
    h=counter('Pharmacist counter',.95,2.50,2.85,.75,.99,cream)
    prop('classic_laptop',1.85,2.55,h+.002,max_size=.38,yaw=180)
    prop('medical_box',.55,2.55,h+.002,max_size=.34)
    for x in [-.05,.14,.34]:prop('medical_tape',x,2.30,h+.003,max_size=.055)
    slot('consultation_counter',(.95,2.11,.68),1.5,.30,'药师咨询与取药指引','printed counter panel',(.10,.30,.20),primary=False)
    bench(-1.73,2.15,1.15,cream);planter(3.62,-.55,.80)
    return {'label':'社区药店','theme':'门头、健康海报、服务公示和咨询指引','start':(3.35,-10.7,2.35),'end':(2.5,-10.1,2.26),'target':(0,.65,1.90),'lens':35}

def barbershop():
    street();daylight(.42);burgundy=simple('Barber burgundy paint',(.19,.035,.035),.48)
    shop_shell(5.7,4.4,3.85,brick,plaster,(-2.35,2.35),2.78)
    slot('barber_name',(0,-.18,3.28),4.50,.62,'理发店店名','painted shop sign',(.20,.05,.035))
    shopfront_glass(-2.31,-.66,frame=oak);shopfront_glass(.66,2.31,frame=oak);shopfront_glass(-.64,.64,door=True,frame=oak)
    a_board('haircut_prices',-2.85,-.80,.82,1.12,'剪发、洗吹、染烫价目表',(.025,.035,.030),yaw=6)
    slot('window_hours',(1.65,.016,1.82),.84,.70,'营业时间与预约方式','paper window notice',(.73,.68,.54))
    # Rotating-pole-style geometry with physical colored bands under a clear sleeve.
    for j in range(12):cylinder('Barber pole band',(2.65,-.25,1.85+j*.055),.12,.054,[cream,burgundy,steel][j%3])
    for z in [1.80,2.50]:cylinder('Barber pole cap',(2.65,-.25,z),.14,.10,steel)
    for x in [-1.35,1.35]:
        prop('BarberShopChair_01',x,2.35,.16,max_size=1.38,yaw=180)
        h=counter('Styling station',x,3.85,1.50,.50,.86,oak)
        mirror=simple('Wall mirror',(.82,.85,.85),.025,1)
        cube('Mirror frame',(x-.59,4.08,1.02),(x+.59,4.18,2.52),oak,.014)
        cube('Mirror face',(x-.54,4.065,1.07),(x+.54,4.08,2.47),mirror,.002)
        prop('spray_paint_bottles',x-.30,3.80,h+.002,max_size=.18)
        prop('metal_jug',x+.35,3.80,h+.002,max_size=.16)
        area('Mirror practical',(x,3.65,2.65),(x,2.4,1.0),40,(1,.83,.66),(.70,.14))
    bench(-1.46,1.08,1.4,oak);prop('potted_plant_04',2.27,3.76,.16,max_size=.70)
    canopy_lights(-.10,2.74,[-1.2,1.2])
    return {'label':'社区理发店','theme':'店招、服务价目表、预约海报和营业告示','start':(3.25,-10.0,2.27),'end':(2.45,-9.45,2.20),'target':(-.1,.55,1.80),'lens':35}

def bakery():
    street();daylight(.43);warm=simple('Bakery warm cream paint',(.73,.62,.43),.60)
    shop_shell(6.6,4.8,4.0,warm,brick,(-2.85,2.85),2.85)
    slot('bakery_name',(0,-.18,3.39),5.40,.64,'烘焙店名称','painted wood sign',(.40,.22,.105))
    awning(0,-.22,2.96,5.90,.95,(.70,.62,.44),(.43,.24,.13))
    shopfront_glass(-2.82,-.70,frame=oak);shopfront_glass(.70,2.82,frame=oak);shopfront_glass(-.68,.68,frame=oak,door=True)
    a_board('bread_today',-3.05,-1.18,.82,1.16,'每日出炉、面包菜单与价格',(.045,.035,.025),yaw=9)
    slot('window_ad',(1.88,.016,1.84),1.05,1.18,'新品与节日礼盒海报','paper poster',(.78,.66,.43))
    # Glazed display cases with actual trays and scan-based pastries.
    for x in [-1.62,1.56]:
        counter('Pastry display base',x,1.62,1.95,.83,.76,oak)
        for xx in [x-.96,x+.96]:cube('Display case frame',(xx-.015,1.20,.76),(xx+.015,2.04,1.40),steel,.003)
        cube('Display front glass',(x-.95,1.195,.78),(x+.95,1.204,1.36),glass,.001)
        cube('Display glass top',(x-.96,1.20,1.36),(x+.96,2.04,1.37),glass,.001)
        for j,xx in enumerate([x-.62,x,x+.62]):
            cube('Bakery tray',(xx-.23,1.36,.78),(xx+.23,1.89,.794),steel,.004)
            prop(['croissant','carrot_cake','hamburger_buns'][j],xx,1.63,.797,max_size=.31,yaw=R.uniform(-10,10))
            slot('pastry_price_'+str(x)+'_'+str(j),(xx,1.21,.91),.25,.14,'面包品名与价签','paper price card',(.75,.71,.59),primary=False,frame=False)
    levels=rack('Bread cooling display',0,4.35,4.5,h=2.5,mat=oak)
    for z in levels:
        for x in [-1.75,-.85,.05,.95,1.85]:prop('hamburger_buns',x,4.31,z+.003,max_size=.45,yaw=R.uniform(-5,5))
    prop('CashRegister_01',2.10,3.18,.96,max_size=.36,yaw=180);counter('Bakery cashier',1.9,3.2,1.4,.65,.96,oak)
    planter(3.68,-.72,.9);canopy_lights(-.12,2.79,[-1.8,0,1.8])
    return {'label':'街边烘焙店','theme':'门头、每日菜单、橱窗广告和糕点价签','start':(3.7,-11.1,2.35),'end':(2.7,-10.5,2.26),'target':(-.1,.65,1.86),'lens':35}

def print_shop():
    street();daylight(.48);blue=simple('Print shop blue',(.07,.16,.28),.43)
    shop_shell(6.1,4.6,3.85,plaster,plaster,(-2.60,2.60),2.75)
    slot('printing_services',(0,-.20,3.27),5.12,.65,'打印复印店名称与主营业务','rigid PVC sign',(.13,.26,.37))
    shopfront_glass(-2.57,-.95,frame=blue);shopfront_glass(1.10,2.57,frame=blue);shopfront_glass(-.93,.32,door=True,frame=blue)
    # Open entrance bay and the long workbench remain accessible.
    slot('window_service_prices',(-1.77,.016,1.52),1.14,1.55,'打印、装订、证件照价目表','paper poster',(.74,.73,.64))
    slot('window_format_ad',(1.84,.016,1.76),.95,1.20,'图文设计与大幅广告业务','paper poster',(.65,.72,.75))
    counter('Print reception',1.55,1.5,1.75,.72,.98,blue)
    prop('classic_laptop',1.85,1.52,.983,max_size=.42,yaw=180)
    prop('vintage_stapler',1.15,1.40,.983,max_size=.14)
    counter('Finishing workbench',.4,3.95,3.6,.75,.90,oak)
    prop('office_notepads',0,3.85,.903,max_size=.28)
    prop('binder_notebook',1.0,3.85,.903,max_size=.30)
    # Copier: service doors, output tray, feeder, control screen and caster feet.
    for x,y in [(-1.70,2.25),(1.65,3.90)]:
        cube('Copier lower cabinet',(x-.39,y-.32,.23),(x+.39,y+.34,.94),cream,.025)
        for z in [.43,.66,.89]:
            cube('Paper cassette',(x-.36,y-.343,z-.17),(x+.36,y-.327,z-.01),ceramic[1],.007)
            cube('Cassette handle',(x-.12,y-.37,z-.075),(x+.12,y-.34,z-.045),black,.007)
        cube('Copier scanning bed',(x-.42,y-.35,.94),(x+.42,y+.35,1.10),black,.015)
        cube('Copier document lid',(x-.40,y-.33,1.10),(x+.40,y+.33,1.16),cream,.013)
        cube('Document feeder',(x-.32,y-.14,1.16),(x+.26,y+.28,1.26),cream,.015)
        cube('Output paper stack',(x-.29,y-.40,.967),(x+.15,y-.08,.985),paper,.001)
        for xx in [x-.3,x+.3]:
            for yy in [y-.23,y+.25]:cylinder('Copier feet',(xx,yy,.20),.036,.10,black)
    for x in [-.65,-.43,-.21]:cylinder('Rolled printing paper',(x,4.2,1.20),.08,.60,paper)
    a_board('print_sidewalk_ad',3.12,-.80,.76,1.0,'复印打印和广告制作促销',(.72,.68,.53),yaw=-7)
    planter(-3.45,-.65,.7)
    return {'label':'图文打印店','theme':'业务招牌、价目表、服务广告和纸张样本','start':(3.25,-10.5,2.30),'end':(2.4,-10.0,2.25),'target':(0,.65,1.82),'lens':35}

def bus_shelter():
    street();daylight(.55);outdoor_backdrop()
    blue=simple('Bus shelter powder coated blue',(.09,.18,.22),.44,.25)
    # Independent street structure, with a route panel beside the waiting bench.
    for x,y in [(-3.0,.25),(-3.0,1.65),(1.50,.25),(1.50,1.65)]:
        cube('Shelter anchor plate',(x-.13,y-.13,.14),(x+.13,y+.13,.18),steel,.006)
        cube('Shelter post',(x-.055,y-.055,.18),(x+.055,y+.055,2.80),blue,.008)
        for dx in [-.09,.09]:cylinder('Anchor bolt',(x+dx,y-.08,.19),.015,.025,steel)
    cube('Shelter roof',(-3.28,-.15,2.75),(1.78,1.97,2.89),blue,.03)
    cube('Roof glass inset',(-3.10,.02,2.89),(1.60,1.79,2.91),glass,.002)
    for x0,x1 in [(-2.94,-.72),(-.66,1.44)]:
        shopfront_glass(x0,x1,1.65,.36,2.67,blue)
    bench(-1.2,1.17,2.70,oak)
    slot('stop_name',(-.76,-.17,2.58),4.28,.25,'公交站名与行驶方向','enamel route header',(.71,.73,.64))
    slot('network_map',(.92,.20,1.59),.80,1.58,'线路站点、换乘与发车时刻','printed route map',(.72,.74,.65))
    # Separate advertising lightbox with true thickness, footings and rear casing.
    cube('Ad lightbox cabinet',(2.15,.25,.28),(3.65,.51,2.63),blue,.025)
    slot('shelter_ad',(2.90,.225,1.47),1.32,2.10,'候车亭品牌广告','backlit poster',(.70,.63,.44))
    for x in [2.34,3.45]:cube('Advertising box foot',(x-.07,.28,.14),(x+.07,.48,.37),steel,.005)
    cylinder('Public bin',(-3.8,.90,.56),.24,.84,darksteel)
    cylinder('Bin lid',(-3.8,.90,1.0),.26,.045,steel)
    prop('street_lamp_01',4.2,2.1,.14,max_size=4.0,yaw=175)
    # Road lines connect the stop to the street rather than an empty world.
    yellow=simple('Faded bus bay paint',(.60,.43,.13),.90)
    for x in [-5,-3,-1,1,3,5]:cube('Bus bay line',(x,-3.45,-.035),(x+1.0,-3.34,-.030),yellow,.001)
    return {'label':'街道公交候车亭','theme':'站名、线路时刻表和独立灯箱广告','start':(4.4,-10.5,2.35),'end':(3.5,-9.8,2.25),'target':(.0,.85,1.55),'lens':35}

def cinema_foyer():
    # An enclosed ticket lobby with clear entrances and a poster gallery.
    burgundy=simple('Cinema burgundy upholstery',(.15,.018,.022),.88)
    navy=simple('Cinema dark wall panels',(.045,.065,.08),.70)
    brass=simple('Aged brass trim',(.48,.33,.13),.30,.70)
    marble=scanned_material('Cinema honed marble','Marble016',1.8,(.55,.53,.48))
    cube('Lobby stone floor',(-5,-7,-.10),(5,5,0),marble)
    cube('Lobby rear wall',(-5,4.95,0),(5,5.12,3.65),navy)
    cube('Lobby left wall',(-5.15,-7,0),(-5,5,3.65),navy)
    cube('Lobby right wall',(5,-7,0),(5.15,5,3.65),navy)
    cube('Lobby ceiling',(-5,-7,3.65),(5,5,3.8),black)
    cube('Rear skirting',(-5,4.89,0),(5,4.95,.13),brass,.005)
    for x in [-4.98,4.94]:cube('Side skirting',(x,-7,0),(x+.04,5,.13),brass,.005)
    fabric=scanned_material('Cinema acoustic fabric','Fabric030',.55,(.22,.17,.15))
    for x in [-4.97,4.94]:
        for y in [-2.8,-1.3,.2,1.7,3.2]:cube('Acoustic wall panel',(x,y,.45),(x+.03,y+1.20,3.15),fabric,.012)
    for i in range(-8,9):
        for j in range(-8,8):
            x=i*.6;y=j*.7
            cube('Floor joint X',(x,y,0),(x+.003,y+.70,.001),grout,0)
    # Main screen doors are distinct from the ticket counter.
    for x in [-3.55,-2.47]:
        cube('Screen entry door',(x-.50,4.90,.02),(x+.50,4.96,2.32),burgundy,.012)
        tube('Door vertical pull',[(x+.33,4.87,.88),(x+.33,4.80,.88),(x+.33,4.80,1.35),(x+.33,4.87,1.35)],.015,brass)
    slot('screen_direction',(-3.01,4.87,2.66),2.13,.36,'影厅编号与入场指引','illuminated wayfinding',(.61,.47,.24),primary=False)
    for i,x in enumerate([-.82,.83,2.48]):
        slot('movie_poster_'+str(i+1),(x,4.88,1.98),1.25,1.78,'正在热映电影海报','backlit paper poster',[(.57,.40,.29),(.30,.45,.50),(.61,.51,.31)][i])
        area('Poster picture light',(x,4.25,3.08),(x,4.9,1.8),32,(1,.86,.66),(.7,.15))
    slot('ticket_information',(-2.55,1.66,2.58),2.10,.51,'票价、排片与购票须知','suspended information board',(.63,.58,.42))
    for x in [-3.4,-1.7]:tube('Information board suspension',[(x,1.70,2.87),(x,1.70,3.65)],.008,steel)
    h=counter('Ticket counter',-2.6,2.1,2.35,.8,1.03,oak)
    prop('classic_laptop',-2.8,2.12,h+.003,max_size=.38,yaw=180)
    prop('CashRegister_01',-1.9,2.15,h+.003,max_size=.32,yaw=180)
    cube('Waiting sofa base',(2.95,2.55,.14),(4.60,3.19,.38),black,.035)
    for x in [3.0,3.80]:
        cube('Upholstered seat cushion',(x,2.52,.38),(x+.76,3.16,.55),burgundy,.055)
        cube('Upholstered back cushion',(x,3.12,.52),(x+.76,3.31,1.09),burgundy,.05)
    for x in [2.88,4.58]:cube('Sofa armrest',(x,2.52,.28),(x+.11,3.25,.71),burgundy,.045)
    # Low queue posts leave every poster unblocked at eye height.
    for x in [-3.7,-1.48]:
        for y in [.35,1.1]:
            cylinder('Queue post base',(x,y,.055),.16,.045,brass)
            cylinder('Queue post',(x,y,.47),.023,.82,brass)
        tube('Queue belt',[(x,.35,.87),(x,1.1,.87)],.022,burgundy)
    for x in [-3.5,0,3.5]:
        area('Lobby ceiling softbox',(x,1.6,3.55),(x,2,.1),95,(1,.83,.63),(1.5,1.0))
        cube('Ceiling practical',(x-.42,1.4,3.59),(x+.42,1.8,3.62),emission('Ceiling diffuser '+str(x),(1,.72,.40),3),.012)
    world=bpy.data.worlds.new('Cinema dim ambient');world.use_nodes=True;world.node_tree.nodes['Background'].inputs[1].default_value=.10;s.world=world
    area('Lobby entrance daylight',(0,-5.5,2.8),(0,3.0,1.4),220,(.8,.88,1),(5,2))
    return {'label':'小型影院前厅','theme':'电影海报、排片票价和影厅导视','start':(3.2,-7.8,1.86),'end':(2.25,-7.05,1.82),'target':(.0,3.7,1.65),'lens':33}

def community_board():
    street();daylight(.58);outdoor_backdrop()
    paint=simple('Community noticeboard forest green',(.065,.15,.095),.53,.25)
    # Masonry garden boundary and brick columns establish a residential entrance.
    for x0,x1 in [(-7,-3.6),(3.6,8)]:cube('Boundary low wall',(x0,2.18,.14),(x1,2.55,.9),brick,.012)
    for x in [-3.5,3.5]:
        cube('Brick gate column',(x-.28,2.04,.14),(x+.28,2.65,2.25),brick,.012)
        cube('Gate column cap',(x-.33,1.99,2.25),(x+.33,2.70,2.34),concrete,.008)
    for x in [-6.5,-6,-5.5,-5,-4.5,-4,4,4.5,5,5.5,6,6.5,7]:
        tube('Boundary fence upright',[(x,2.35,.90),(x,2.35,1.85)],.017,paint)
    for z in [1.05,1.65]:
        tube('Fence rail left',[(-7,2.35,z),(-3.7,2.35,z)],.02,paint)
        tube('Fence rail right',[(3.7,2.35,z),(7.5,2.35,z)],.02,paint)
    for x in [-2.75,2.75]:cube('Noticeboard post',(x-.065,.75,.14),(x+.065,.89,2.96),paint,.012)
    cube('Noticeboard cabinet',(-2.86,.68,.67),(2.86,.94,2.70),paint,.018)
    slot('community_heading',(0,.645,2.48),5.30,.28,'社区名称与宣传栏栏目','painted header',(.24,.34,.22))
    for i,x in enumerate([-1.83,0,1.83]):
        slot('notice_panel_'+str(i+1),(x,.645,1.56),1.61,1.32,['社区通知与办事指南','公益宣传与活动招募','邻里公告与便民电话'][i],'paper bulletin panel',[(.74,.69,.53),(.64,.72,.64),(.70,.68,.58)][i])
        # A realistic glazed notice case has hinges and a small keyed latch.
        for z in [1.05,2.12]:cube('Case hinge',(x-.87,.58,z-.04),(x-.84,.69,z+.04),steel,.003)
        cylinder('Case lock',(x+.83,.62,1.55),.016,.015,steel,(math.pi/2,0,0))
    # Actual pitched metal cap, not a hovering decorative roof.
    mesh('Board rain canopy',[(-3.05,.20,2.83),(3.05,.20,2.83),(3.05,.83,3.07),(-3.05,.83,3.07),(-3.05,1.42,2.83),(3.05,1.42,2.83)],[(0,1,2,3),(3,2,5,4)],paint,.025)
    bench(-3.9,-.1,1.7);planter(3.65,.55,.90);planter(-3.50,1.45,.65)
    for x in [-1.8,1.8]:tube('Canopy support',[(x,.84,2.7),(x,.84,3.05)],.025,paint)
    return {'label':'小区入口公告栏','theme':'社区通知、公益宣传、活动海报和便民公告','start':(3.75,-9.3,2.15),'end':(2.85,-8.8,2.08),'target':(-.1,.85,1.57),'lens':35}

def parcel_station():
    street();daylight(.51);orange=simple('Parcel station orange',(.65,.25,.045),.5)
    shop_shell(7.4,5.1,4.0,plaster,plaster,(-3.18,3.18),2.80)
    slot('station_name',(0,-.18,3.33),6.08,.69,'快递驿站名称','aluminium composite sign',(.65,.31,.08))
    # Open working entrance on the left, parcel lockers on the right.
    cube('Roller shutter housing',(-3.22,-.16,2.65),(.60,.12,2.81),steel,.025)
    for z in [2.62,2.68,2.74]:cube('Rolled shutter edge',(-3.18,-.19,z),(.57,-.12,z+.02),darksteel,.003)
    cube('Parcel locker body',(.83,.02,.16),(3.18,.62,2.62),cream,.02)
    slot('locker_instructions',(2.0,-.01,2.46),2.12,.25,'智能柜使用说明','printed panel',(.64,.68,.62),primary=False)
    for col in range(4):
        for row in range(5):
            x=.90+col*.56;z=.22+row*.40
            cube('Locker door',(x,-.012,z),(x+.53,.014,z+.37),orange if (col+row)%7==0 else cream,.007)
            cube('Locker pull',(x+.43,-.03,z+.13),(x+.46,-.012,z+.23),steel,.003)
            slot(f'locker_number_{col}_{row}',(x+.13,-.018,z+.25),.13,.075,'柜格编号','vinyl number',(.70,.70,.62),primary=False,frame=False)
    a_board('pickup_instructions',-3.47,-1.02,.82,1.15,'取件流程、寄件价目与营业时间',(.73,.69,.53),yaw=6)
    slot('shipping_poster',(.35,-.19,1.55),.70,1.60,'寄件服务与包装收费公示','printed vertical board',(.66,.71,.68))
    levels=rack('Parcel shelving back',-.9,4.65,5.3,h=2.5,mat=steel)
    for j,z in enumerate(levels):
        for i in range(9):prop('cardboard_box_01',-3.13+i*.57,4.60,z+.002,max_size=.34+R.random()*.12,yaw=R.uniform(-6,6))
    h=counter('Parcel intake desk',-1.6,1.65,2.0,.80,.95,oak)
    prop('classic_laptop',-1.90,1.70,h+.003,max_size=.38,yaw=180)
    for x,y in [(-.98,1.54),(-2.19,2.70),(-2.61,2.75)]:prop('cardboard_box_01',x,y,h+.002 if y<2 else .16,max_size=.40)
    prop('plastic_crate_01',-3.50,.85,.14,max_size=.52,yaw=8)
    canopy_lights(-.10,2.77,[-2.1,1.7]);planter(4.0,.25,.7)
    return {'label':'社区快递驿站','theme':'店招、取件流程、寄件价目和柜格标识','start':(4.1,-12.2,2.40),'end':(3.0,-11.5,2.30),'target':(-.05,.65,1.87),'lens':35}

FIRST_BUILDERS={f.__name__:f for f in [tea_shop,convenience_store,pharmacy,barbershop,bakery,print_shop,bus_shelter,cinema_foyer,community_board,parcel_station]}

"""Batch 2: ten different spatial types. No storefront or previous scene recipe is used."""


def room(w,d,h,wall=None,ground=None):
    wall=wall or plaster;ground=ground or concrete
    cube('Continuous room floor',(-w/2,-9,0),(w/2,d,.14),ground)
    cube('Back wall',(-w/2,d,.14),(w/2,d+.18,h),wall)
    cube('Left wall',(-w/2-.18,-9,.14),(-w/2,d,h),wall)
    cube('Right wall',(w/2,-9,.14),(w/2+.18,d,h),wall)
    cube('Ceiling',(-w/2,-9,h),(w/2,d,h+.16),plaster)
    for x in [-w/2,w/2-.035]:cube('Wall skirting',(x,-9,.14),(x+.035,d,.27),darksteel,.003)
    world=bpy.data.worlds.new('Interior ambient');world.use_nodes=True;world.node_tree.nodes['Background'].inputs[1].default_value=.14;s.world=world
    area('Entrance fill',(-1,-5,h-.4),(0,d*.65,1.2),220,(.83,.91,1),(w*.65,2))

def light_strip(x,y,z,w=1.3,power=70,col=(1,.91,.77)):
    cube('Ceiling light housing',(x-w/2,y-.11,z),(x+w/2,y+.11,z+.06),cream,.009)
    cube('Ceiling light diffuser',(x-w/2+.025,y-.09,z-.006),(x+w/2-.025,y+.09,z),emission('Practical diffuser',col,2.5),.005)
    area('Practical illumination',(x,y,z-.02),(x,y,.2),power,col,(w,.19))

def post_sign(sid,x,y,w,h,role,z=.85,base=(.65,.67,.58),yaw=0,medium='outdoor sign'):
    slot(sid,(x,y,z+h/2),w,h,role,medium,base,yaw)
    T=Matrix.Translation((x,y,0))@Matrix.Rotation(math.radians(yaw),4,'Z')
    for xx in [-w*.36,w*.36]:
        ob=cube('Sign support post',(xx-.025,.024,.14),(xx+.025,.085,z+h+.04),steel,.005);ob.matrix_world=T@ob.matrix_world
        foot=cube('Sign post foot',(xx-.13,-.15,.14),(xx+.13,.23,.18),steel,.006);foot.matrix_world=T@foot.matrix_world

def hang_sign(sid,x,y,z,w,h,role,ceiling=3.8,base=(.13,.22,.25)):
    slot(sid,(x,y,z),w,h,role,'suspended directional sign',base)
    for xx in [x-w*.40,x+w*.40]:tube('Sign hanging rods',[(xx,y+.025,z+h/2),(xx,y+.025,ceiling)],.009,steel)

def rotate_new(before,center,yaw):
    T=Matrix.Translation(center)@Matrix.Rotation(math.radians(yaw),4,'Z')@Matrix.Translation(-Vector(center))
    for ob in s.objects:
        if ob.name not in before:ob.matrix_world=T@ob.matrix_world

def facing_bench(x,y,w,yaw=0,mat=None):
    before=set(o.name for o in s.objects);bench(x,y,w,mat);rotate_new(before,(x,y,0),yaw)

def cone(name,x,y,z,r=.16,h=.50):
    orange=simple('Safety cone orange',(.72,.19,.025),.65)
    cube(name+' foot',(x-r-.04,y-r-.04,z),(x+r+.04,y+r+.04,z+.04),black,.014)
    bpy.ops.mesh.primitive_cone_add(vertices=40,radius1=r,radius2=r*.18,depth=h,location=(x,y,z+.04+h/2));o=bpy.context.object;o.name=name;o.data.materials.append(orange)
    bpy.ops.mesh.primitive_cone_add(vertices=40,radius1=r*.58,radius2=r*.43,depth=h*.18,location=(x,y,z+.04+h*.60));bpy.context.object.data.materials.append(cream)

def market_hall():
    tile=scanned_material('Market concrete tiles','Tiles043',1.2,(.49,.52,.48));room(12,10,4.7,plaster,tile)
    green=simple('Market green painted steel',(.075,.20,.13),.56);weathered_paint(green)
    # Roof trusses, wet-floor drainage and separate vendor islands.
    for y in [1.0,4.3,7.6]:
        for x in [-5.2,5.2]:cube('Hall column',(x-.10,y-.10,.14),(x+.10,y+.10,4.6),green,.012)
        tube('Roof truss bottom',[(-5.2,y,3.75),(5.2,y,3.75)],.045,green)
        tube('Roof truss top',[(-5.2,y,4.45),(5.2,y,4.45)],.045,green)
        for i in range(9):tube('Roof truss diagonal',[(-5.2+i*1.15,y,3.75),(-4.05+i*1.15,y,4.45)],.026,green)
        light_strip(0,y,4.1,2.2,120,(1,.93,.80))
    cube('Drain channel',(-.14,-2,.142),(.14,9.8,.15),black,.002)
    for i in range(80):cube('Drain grille',(-.14,-2+i*.145,.15),(.14,-1.98+i*.145,.16),steel,.002)
    colors=[simple('Produce crate '+str(i),c,.72) for i,c in enumerate([(.08,.23,.12),(.38,.15,.05),(.15,.19,.22)])]
    # Scanned produce is grouped by commodity, with a small supported price card.
    for k,(x,y,w) in enumerate([(-2.75,2.0,3.5),(2.55,4.7,3.8),(-2.8,7.1,3.5)]):
        h=counter('Vendor tiled counter',x,y,w,.95,.97,ceramic[3])
        for j in range(5):
            xx=x-w/2+.37+j*(w-.70)/4
            cube('Produce tray base',(xx-.27,y-.36,h),(xx+.27,y+.34,h+.045),colors[k],.008)
            for side in [-1,1]:cube('Produce crate side',(xx-.29,y-.36 if side<0 else y+.30,h),(xx+.29,y-.32 if side<0 else y+.34,h+.19),colors[k],.005)
            aid=['sweet_potato','yellow_onion','food_lime_01','lemon','food_pears_asian_01'][j]
            for q in range(6):prop(aid,xx-.17+(q%3)*.16,y-.19+(q//3)*.27,h+.05,max_size=.14,yaw=R.uniform(-40,40))
            slot(f'produce_price_{k}_{j}',(xx,y-.50,1.18),.30,.19,'蔬菜品名、产地和价格','paper price card',(.76,.71,.51),primary=False,frame=False)
            tube('Price card clip',[(xx,y-.49,1.10),(xx,y-.49,.97),(xx,y-.35,.97)],.006,steel)
        for xx in [x-w/2+.10,x+w/2-.10]:cube('Vendor sign upright',(xx-.025,y+.35,.95),(xx+.025,y+.41,2.55),green,.004)
        slot('vendor_header_'+str(k),(x,y+.33,2.30),w-.12,.46,'摊位名称与经营品类','enamel stall header',(.12,.28,.17),primary=k<2)
    post_sign('market_price_notice',4.7,1.0,.95,1.35,'市场公告与价格公示',.70,(.70,.72,.59),yaw=-8)
    prop('plastic_crate_02',-4.85,3.0,.14,max_size=.65)
    prop('plastic_crate_01',-4.82,3.06,.55,max_size=.52)
    hang_sign('market_wayfinding',-.1,6.9,3.28,3.4,.5,'农贸市场分区导视',4.6,(.62,.53,.31))
    return {'label':'有顶棚菜市场','theme':'摊位招牌、蔬菜价签、价格公示、分区导视','start':(4.5,-7.7,2.18),'end':(3.5,-7.05,2.1),'target':(-.2,3.8,1.85),'lens':30}

def metro_concourse():
    terrazzo=scanned_material('Station terrazzo','Terrazzo018',.40,(.68,.70,.67));room(12,12,4.1,ceramic[2],terrazzo)
    blue=simple('Metro deep blue enamel',(.035,.12,.20),.38)
    for x in [-4.6,4.6]:
        cube('Station column',(x-.22,3.3,.14),(x+.22,3.75,4.1),ceramic[0],.02)
        cube('Column safety band',(x-.225,3.295,.87),(x+.225,3.755,1.1),blue,.005)
    for y in [0,3,6,9]:
        for x in [-3,0,3]:light_strip(x,y,3.89,1.8,70,(.87,.94,1))
    # Ticket machines: separate cabinet, screen, payment slot and ticket outlet.
    for j,x in enumerate([-3.75,-2.55]):
        cube('Ticket machine body',(x-.48,2.82,.14),(x+.48,3.51,2.10),blue,.04)
        slot('ticket_machine_screen_'+str(j),(x,2.796,1.50),.66,.65,'购票页面与操作说明','machine display',(.36,.53,.58),primary=False)
        cube('Payment fascia',(x-.37,2.75,.73),(x+.37,2.82,1.10),steel,.012)
        cube('Ticket outlet',(x-.20,2.724,.85),(x+.20,2.752,.90),black,.008)
        slot('ticket_machine_header_'+str(j),(x,2.78,1.99),.80,.15,'自动售票机标识','printed machine label',(.68,.73,.70),primary=False)
    slot('metro_route_map',(-3.25,5.975,2.20),2.30,1.54,'轨道交通线路图与票价说明','backlit paper poster',(.70,.73,.67))
    cube('Route map wall',(-4.65,6.0,.14),(-1.85,6.18,3.4),plaster)
    for x in [-.60,.50,1.60,2.70]:
        cube('Fare gate cabinet',(x-.19,3.3,.14),(x+.19,5.10,1.06),steel,.07)
        cube('Fare reader',(x-.13,3.58,1.065),(x+.13,3.92,1.09),black,.015)
    for x in [-.02,1.08,2.18]:cube('Transparent gate leaf',(x-.32,4.1,.55),(x+.32,4.12,1.22),glass,.012)
    hang_sign('station_direction',1.0,4.0,3.10,3.95,.59,'线路方向、站名和出口指引',4.1,(.035,.13,.21))
    post_sign('travel_notice',4.3,2.1,.95,1.35,'乘车公告与服务说明',.70,(.70,.74,.70))
    # Corridor continues to an actual stair flight rather than a black portal.
    for i in range(9):cube('Access stair',(1.65,8+i*.35,.14+i*.16),(4.1,8+(i+1)*.35,.30+i*.16),concrete,.01)
    for x in [1.72,4.03]:tube('Stair handrail',[(x,7.85,1.0),(x,11.2,2.55)],.035,steel)
    tactile=simple('Tactile paving',(.64,.47,.13),.85)
    for j in range(43):
        for x in [-.27,-.15,-.03,.09,.21]:cube('Tactile floor ridge',(x,-4+j*.27,.142),(x+.026,-3.78+j*.27,.154),tactile,.006)
    return {'label':'地铁站厅','theme':'站名导视、线路图、乘车公告和售票终端','start':(4.0,-7.5,2.20),'end':(3.0,-6.8,2.14),'target':(.0,4.3,1.9),'lens':30}

def parking_lobby():
    bare=scanned_material('Garage poured concrete','Concrete047A',2.8,(.57,.58,.55));room(14,14,3.5,bare,concrete)
    orange=simple('Garage orange marking',(.61,.26,.055),.70);weathered_paint(orange)
    for y in [1.7,6.2,10.7]:
        cube('Garage ceiling beam',(-7,y-.18,3.12),(7,y+.18,3.5),bare,.018)
        for x in [-5.3,4.5]:
            cube('Garage square column',(x-.27,y-.27,.14),(x+.27,y+.27,3.35),bare,.018)
            cube('Column orange band',(x-.277,y-.277,.76),(x+.277,y+.277,1.3),orange,.003)
        light_strip(0,y,3.11,1.6,85,(.88,.95,1))
    for x in [-3.5,-1.1,1.3]:tube('Ceiling fire pipe',[(x,-7,3.23),(x,13.8,3.23)],.040,red)
    # Marked bays and a covered stored vehicle give depth behind the payment lane.
    paint=simple('Garage white floor paint',(.66,.67,.57),.8)
    for x in [-6.5,-3.95,-1.4]:cube('Parking bay sideline',(x,5.0,.145),(x+.08,10.4,.149),paint,.001)
    cube('Parking bay back line',(-6.5,10.35,.145),(-1.3,10.43,.149),paint,.001)
    prop('covered_car',-5.0,7.9,.14,max_size=4.0,yaw=0)
    for x in [-5.6,-4.5]:cube('Wheel stop',(x-.35,9.8,.15),(x+.35,10.0,.25),black,.035)
    cube('Payment machine',(-2.12,2.0,.14),(-1.18,2.7,2.06),orange,.04)
    slot('payment_screen',(-1.65,1.975,1.47),.65,.75,'缴费操作说明','machine display',(.48,.62,.62))
    cube('Payment card slot',(-1.84,1.95,.88),(-1.47,1.98,.93),black,.008)
    post_sign('parking_tariff',-3.38,2.3,1.25,1.52,'停车收费、优惠和服务电话',.65,(.69,.72,.65))
    cube('Barrier gate housing',(2.8,3.0,.14),(3.35,3.55,1.27),orange,.03)
    cube('Barrier arm',(-.35,3.20,1.12),(3.05,3.30,1.23),cream,.015)
    for i in range(6):cube('Gate arm reflective stripe',(-.2+i*.54,3.19,1.12),(.04+i*.54,3.205,1.23),red,.002)
    hang_sign('parking_exit',1.25,5.2,2.76,3.2,.45,'出口、楼层和行车方向',3.5,(.11,.22,.21))
    cone('Lane safety cone',3.5,1.8,.14)
    return {'label':'地下停车场缴费区','theme':'收费标准、自助缴费、出口与楼层导视','start':(5.2,-7.8,2.0),'end':(4.3,-7.1,1.95),'target':(-.15,3.8,1.62),'lens':31}

def construction_gate():
    street();daylight(.68)
    metal=scanned_material('Construction corrugated sheets','CorrugatedSteel009',1.4,(.42,.53,.58))
    yellow=simple('Construction safety yellow',(.70,.47,.04),.64)
    for x0,x1 in [(-8,1.0),(4.6,9)]:
        cube('Corrugated site enclosure',(x0,1.65,.14),(x1,1.72,2.75),metal,.005)
        for x in range(math.ceil(x0),math.floor(x1)+1):cube('Enclosure vertical rib',(x-.025,1.59,.14),(x+.025,1.79,2.82),steel,.004)
    for x in [1.1,4.5]:cube('Gate post',(x-.10,1.55,.14),(x+.10,1.85,3.35),darksteel,.012)
    cube('Gate header',(1.0,1.53,3.13),(4.6,1.88,3.38),darksteel,.012)
    slot('site_project_information',(-3.0,1.54,1.65),3.28,1.72,'工程项目公示、施工单位和工期','weatherproof information board',(.68,.72,.67))
    slot('site_safety_notice',(-.15,1.54,1.64),1.62,1.72,'安全须知、警示与应急联系方式','weatherproof safety board',(.74,.61,.27))
    slot('gate_name',(2.8,1.50,3.24),3.18,.24,'施工入口标识','painted gate sign',(.68,.52,.15),primary=False)
    # Partly open gate is a real framed mesh leaf, attached to the right post.
    for z in [.35,2.55]:tube('Gate frame horizontal',[(3.4,1.72,z),(4.48,1.72,z)],.035,steel)
    for x in [3.4,4.48]:tube('Gate frame vertical',[(x,1.72,.35),(x,1.72,2.55)],.035,steel)
    for x in [3.48+i*.10 for i in range(10)]:tube('Gate wire',[(x,1.72,.36),(x,1.72,2.54)],.003,steel)
    for z in [.4+i*.10 for i in range(22)]:tube('Gate cross wire',[(3.41,1.72,z),(4.47,1.72,z)],.003,steel)
    # Visible construction beyond the fence: footings, columns, beams and scaffolding.
    bare=scanned_material('Unfinished reinforced concrete','Concrete032',2.0,(.59,.57,.51))
    for x in [-5,-1,3,7]:
        for y in [5,9]:cube('Structural column',(x-.22,y-.22,.14),(x+.22,y+.22,5.4),bare,.013)
    for y in [5,9]:cube('Unfinished beam',(-5.3,y-.3,4.8),(7.3,y+.3,5.3),bare,.012)
    for x in [-5,-1,3,7]:cube('Longitudinal beam',(x-.26,4.7,4.8),(x+.26,9.3,5.3),bare,.012)
    cube('Incomplete upper concrete slab',(-5.3,5.0,5.3),(2.8,9.3,5.49),bare,.009)
    cube('Site hardstanding',(-9,1.8,.10),(11,17,.145),concrete)
    cube('Far site boundary',(-12,16,.14),(14,16.2,2.5),metal)
    for x in [-10,-5,1,7,13]:prop('tree_small_02',x,19,.14,max_size=6.2,yaw=x*9)
    for x in [-6.2,-4.2,-2.2]:
        for y in [3.5,4.7]:tube('Scaffold upright',[(x,y,.14),(x,y,5.9)],.035,steel)
    for z in [1.7,3.4,5.1]:
        for y in [3.5,4.7]:tube('Scaffold ledger',[(-6.2,y,z),(-2.2,y,z)],.029,steel)
        for x in [-6.2,-4.2]:tube('Scaffold cross brace',[(x,3.5,z-1.55),(x+2,3.5,z)],.021,steel)
    prop('cement_bag',5.6,2.9,.14,max_size=.70)
    prop('cement_bag',5.7,2.95,.40,max_size=.64,yaw=8)
    prop('wooden_crate_01',6.5,3.2,.14,max_size=1.1)
    prop('concrete_road_barrier',-5.7,-.52,.14,max_size=1.9)
    for x in [1.5,4.9]:cone('Worksite cone',x,.6,.14)
    return {'label':'建筑工地入口','theme':'项目公示、安全告示、施工标识与应急信息','start':(4.0,-11.1,2.4),'end':(3.0,-10.5,2.3),'target':(-.6,2.2,2.05),'lens':32}

def park_trailhead():
    daylight(.70)
    soil=scanned_material('Park soil','Ground108',2.0,(.40,.53,.27));pathmat=scanned_material('Park gravel','Ground109',1.5,(.62,.61,.47))
    cube('Park ground',(-70,-30,-.06),(70,80,.12),soil)
    mesh('Curving walking trail',[(-2.2,-15,.145),(2.2,-15,.145),(2.15,3,.145),(4.8,9,.145),(6.2,22,.145),(3.8,22,.145),(2.9,9,.145),(-1.7,3,.145)],[(0,1,2,3,4,5,6,7)],pathmat,.02)
    for x,y,size in [(-7,8,7),(-3,11,8),(4,13,8),(8,7,7),(-9,1,6),(8,20,9),(-8,22,10)]:prop('tree_small_02',x,y,.12,max_size=size,yaw=R.uniform(0,360))
    for y in [26,36]:
        for x in range(-24,29,5):prop('tree_small_02',x+R.uniform(-1,1),y+R.uniform(-1,1),.12,max_size=R.uniform(8,11),yaw=R.uniform(0,360))
    for x,y in [(-4.5,3),(-5.8,.8),(4.7,4),(6,1),(-3.3,6),(3.4,7)]:prop('shrub_03',x,y,.12,max_size=1.1+R.random()*.5)
    for side in [-1,1]:
        for i in range(8):prop('fern_02',side*R.uniform(4.8,6.8),-.2+i*.80,.12,max_size=R.uniform(.55,.85),yaw=R.uniform(0,360))
    # Timber entrance arch and two grounded information structures.
    for x in [-2.2,2.2]:
        for y in [2.4,3.1]:cube('Trail arch timber post',(x-.10,y-.10,.14),(x+.10,y+.10,3.3),oak,.02)
    for y in [2.4,3.1]:cube('Trail arch crossbeam',(-2.6,y-.13,3.12),(2.6,y+.13,3.40),oak,.025)
    for x in [-2.4,-1.2,0,1.2,2.4]:cube('Pergola rafter',(x-.08,2.05,3.40),(x+.08,3.45,3.53),wood,.014)
    slot('park_entrance',(.0,2.25,3.15),3.9,.38,'公园名称与步道入口','carved wood sign',(.32,.24,.12))
    post_sign('trail_map',-3.63,1.35,1.95,1.55,'公园导览、步道路线与服务设施',.75,(.64,.69,.52),yaw=7,medium='weatherproof park map')
    post_sign('park_rules',3.62,1.35,1.28,1.40,'游园须知与生态保护提示',.75,(.59,.65,.46),yaw=-8)
    # Caps keep rain off map boards and physically connect to their backing.
    cube('Map weather cap',(-4.70,1.15,2.33),(-2.57,1.64,2.40),oak,.018)
    facing_bench(-4.1,-1.0,1.7,20)
    prop('metal_trash_can',4.8,2.4,.14,max_size=.75)
    for x,y in [(-2.9,3.7),(-3.7,4.1),(3.2,3.7),(4.1,4.0)]:
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=1,location=(x,y,.30));o=bpy.context.object;o.name='Trail boundary boulder';o.scale=(.5,.36,.32);o.data.materials.append(scanned_material('Park rock '+str(x),'Rock058',.6))
    return {'label':'公园步道入口','theme':'公园名称、导览地图、游园须知和路线提示','start':(5.3,-11.5,2.30),'end':(4.2,-10.8,2.20),'target':(-.10,2.0,1.95),'lens':31}

def exhibition_booth():
    carpet=scanned_material('Convention hall carpet','Carpet016',1.0,(.38,.43,.46));room(17,13,6,plaster,carpet)
    blue=simple('Exhibition petrol blue',(.04,.16,.21),.65);weathered_paint(blue)
    cube('Booth platform',(-3.8,.7,.14),(3.8,6.2,.24),concrete,.018)
    cube('Booth back wall',(-3.8,6.02,.24),(3.8,6.20,3.10),blue,.012)
    cube('Booth left wing',(-3.8,2.1,.24),(-3.65,6.1,3.10),blue,.012)
    cube('Booth right short wing',(3.65,4.5,.24),(3.8,6.1,3.10),blue,.012)
    slot('brand_backdrop',(0,5.995,2.11),4.9,1.63,'展商品牌、产品主题与宣传主视觉','printed fabric backdrop',(.63,.69,.65))
    post_sign('exhibition_agenda',-3.0,1.15,.92,1.85,'展品目录、活动日程和产品介绍',.30,(.68,.62,.47))
    post_sign('product_banner',3.0,1.80,.92,1.85,'产品广告与联系信息',.30,(.39,.57,.61))
    h=counter('Exhibition reception',-.4,1.70,1.80,.65,1.07,cream)
    slot('reception_logo',(-.4,1.355,.73),1.48,.44,'展台接待台品牌','printed counter panel',(.11,.27,.30),primary=False)
    prop('classic_laptop',-.6,1.75,h+.003,max_size=.40,yaw=180)
    for x,aid in [(-1.6,'vintage_video_camera'),(.2,'Camera_01'),(1.95,'vintage_binocular')]:
        cube('Product display plinth',(x-.37,3.9,.24),(x+.37,4.65,1.02),cream,.018)
        prop(aid,x,4.27,1.025,max_size=.48)
        slot('product_description_'+aid,(x,3.88,.80),.57,.25,'展品名称与规格','paper label',(.76,.73,.64),primary=False)
    # Four real truss uprights and a ceiling grid carry event lighting.
    for x in [-5.2,5.2]:
        for y in [.3,7.6]:
            for dx in [-.1,.1]:tube('Truss upright',[(x+dx,y,.14),(x+dx,y,5.4)],.035,steel)
            for z in [i*.4+.3 for i in range(13)]:tube('Truss diagonal',[(x-.1,y,z),(x+.1,y,z+.4)],.018,steel)
    for y in [.3,7.6]:
        for z in [5.1,5.4]:tube('Truss span',[(-5.3,y,z),(5.3,y,z)],.035,steel)
    for x in [-3,0,3]:light_strip(x,3.2,5.2,1.4,150,(.91,.96,1))
    hang_sign('booth_number',0,3.0,3.95,2.1,.5,'展位号与企业名称',5.2,(.08,.20,.26))
    for x in [-6.8,6.8]:
        cube('Neighbouring exhibition partition',(x-.8,8.2,.14),(x+.8,8.4,3.1),plaster)
        counter('Neighbouring exhibition desk',x,7.2,1.4,.6,1.0,cream)
    return {'label':'展会独立展位','theme':'品牌主视觉、产品广告、展品标签和展位号','start':(4.5,-8.6,2.25),'end':(3.5,-7.9,2.18),'target':(-.1,3.9,2.0),'lens':31}

def fitness_studio():
    rubber=scanned_material('Fitness rubber floor','Asphalt033',.55,(.20,.23,.23));room(11,7.3,3.8,plaster,rubber)
    green=simple('Gym olive wall',(.16,.22,.13),.8);weathered_paint(green)
    cube('Feature wall',(-5.4,7.20,.14),(5.4,7.3,3.8),green)
    slot('gym_brand',(.2,7.175,2.9),4.5,.65,'健身房名称与训练理念','painted wall sign',(.64,.65,.46))
    post_sign('class_schedule',-3.7,1.65,1.20,1.55,'课程安排、会员活动与训练须知',.60,(.70,.71,.60),yaw=8)
    slot('training_rules',(3.6,7.17,1.75),1.25,1.5,'器械使用规则与安全提示','paper poster',(.68,.68,.55))
    # Wall mirrors behind the equipment; gym layout keeps a free central aisle.
    mirror=simple('Gym mirror',(.75,.78,.77),.045,1)
    cube('Mirror panel',(-4.8,7.16,.65),(-1.1,7.18,2.65),mirror,.005)
    for y in [1.0,4.0,6.3]:
        light_strip(0,y,3.57,1.7,110,(.95,.98,1))
    # Two padded benches with weight racks; all equipment rests on the rubber floor.
    for x in [-2.8,.5]:
        cube('Weight bench cushion',(x-.25,4.1,.58),(x+.25,5.65,.72),black,.06)
        for y in [4.25,5.40]:tube('Bench leg',[(x-.31,y,.15),(x-.20,y,.57),(x+.20,y,.57),(x+.31,y,.15)],.032,steel)
        for xx in [x-.68,x+.68]:
            tube('Weight rack upright',[(xx,5.6,.14),(xx,5.6,1.52)],.035,steel)
            tube('Weight rack foot',[(xx,5.20,.16),(xx,6.0,.16)],.035,steel)
        cylinder('Barbell shaft',(x,5.6,1.43),.019,1.95,steel,(0,math.pi/2,0))
        for dx in [-.80,-.71,.71,.80]:cylinder('Barbell plate',(x+dx,5.6,1.43),.20,.055,black,(0,math.pi/2,0))
    # Suspended punching bag has a real four-point chain and ceiling anchor.
    cylinder('Punching bag',(4.5,4.5,1.50),.25,1.35,green)
    for dx,dy in [(.16,0),(-.16,0),(0,.16),(0,-.16)]:tube('Bag suspension',[(4.5+dx,4.5+dy,2.175),(4.5,4.5,2.80),(4.5,4.5,3.8)],.008,steel)
    h=counter('Gym reception counter',-.1,.80,1.8,.65,.99,oak)
    slot('membership_info',(-.1,.46,.68),1.50,.42,'会员办理、私教服务与活动价格','printed counter panel',(.58,.62,.43))
    prop('classic_laptop',-.30,.82,h+.004,max_size=.35,yaw=180)
    prop('plastic_bottle_gallon',2.0,6.4,.14,max_size=.38)
    return {'label':'健身房接待与训练区','theme':'品牌墙、课程表、会员活动和训练规则','start':(4.0,-7.4,2.02),'end':(3.0,-6.8,1.95),'target':(-.1,4.0,1.82),'lens':30}

def clinic_waiting():
    floor_mat=scanned_material('Clinic porcelain floor','Tiles074',1.25,(.72,.75,.72));room(10,7,3.5,plaster,floor_mat)
    teal=simple('Clinic pale teal',(.25,.43,.39),.45);weathered_paint(teal)
    cube('Rear lower wall band',(-5,6.94,.14),(5,7,1.05),teal)
    # Check-in counter, two consulting-room doors and a waiting aisle.
    for x in [-3.7,-2.2]:
        cube('Consulting door frame',(x-.62,6.88,.14),(x+.62,7.01,2.58),cream,.012)
        cube('Consulting room door',(x-.56,6.855,.16),(x+.56,6.89,2.52),teal,.012)
        tube('Consulting door pull',[(x+.39,6.82,.95),(x+.39,6.77,.95),(x+.39,6.77,1.26),(x+.39,6.82,1.26)],.012,steel)
        slot('consulting_room_'+str(x),(x,6.83,2.22),.65,.20,'诊室名称与门牌','printed door label',(.75,.77,.69),primary=False)
    slot('clinic_department',(1.25,6.90,2.81),3.80,.57,'诊所名称与科室导视','wall-mounted department sign',(.23,.43,.39))
    h=counter('Clinic reception',.65,4.85,2.8,.78,1.02,cream)
    slot('registration_guidance',(.65,4.44,.70),2.25,.43,'登记、咨询、缴费与取药指引','printed counter panel',(.29,.45,.40),primary=False)
    prop('classic_laptop',.20,4.9,h+.003,max_size=.39,yaw=180)
    prop('medical_box',1.48,4.88,h+.003,max_size=.27)
    prop('office_notepads',.9,4.75,h+.003,max_size=.22)
    post_sign('clinic_visit_process',-3.85,2.0,1.12,1.53,'就诊流程与预约须知',.62,(.70,.75,.69),yaw=8)
    slot('clinic_health_notice',(3.5,6.9,1.90),1.18,1.40,'健康宣传与公共卫生通知','paper poster',(.69,.74,.63))
    # Waiting benches face the centre of the room; no backwards seating.
    for y in [1.8,4.0]:facing_bench(3.85,y,1.65,-90,teal)
    for y in [1.3,4.3,6.0]:light_strip(0,y,3.30,1.7,115,(.96,1,1))
    prop('potted_plant_04',-4.25,5.50,.14,max_size=1.05)
    cube('Reception floor mat',(-1.0,3.8,.145),(2.1,4.4,.159),teal,.006)
    return {'label':'社区诊所候诊区','theme':'科室导视、就诊流程、健康宣传和服务指引','start':(3.6,-7.1,1.95),'end':(2.7,-6.4,1.91),'target':(-.1,4.5,1.77),'lens':31}

def coffee_cart_plaza():
    daylight(.67)
    paving=scanned_material('Plaza limestone paving','Concrete048',1.8,(.69,.65,.55))
    cube('Plaza paved ground',(-20,-20,0),(20,24,.14),paving)
    for x in range(-14,15):
        cube('Paving joint',(x*.8,-15,.141),(x*.8+.008,20,.143),grout,0)
    for y in range(-15,20):cube('Paving cross joint',(-15,y*.8,.141),(15,y*.8+.008,.143),grout,0)
    # Terraced planting beds and low civic walls create a distinct outdoor plaza.
    for x,y in [(-5.3,5.8),(5.6,7.0)]:
        cylinder('Raised circular planter',(x,y,.42),1.85,.56,concrete)
        cylinder('Planter soil',(x,y,.71),1.72,.04,grout)
        prop('tree_small_02',x,y,.73,max_size=5.5)
        for dx,dy in [(-1.0,.6),(.7,1.0),(.6,-.8)]:prop('fern_02',x+dx,y+dy,.73,max_size=.70)
    cube('Plaza garden boundary',(-12,11,.14),(12,11.4,1.25),brick,.012)
    for x in [-8,-3,2,7]:prop('shrub_03',x,12,.14,max_size=2.5)
    for x in [-12,-7,-2,3,8,13]:prop('tree_small_02',x,16,.14,max_size=7.0+R.random()*1.5,yaw=R.uniform(0,360))
    prop('CoffeeCart_01',0,1.65,.14,max_size=2.20,yaw=0)
    canvas=simple('Coffee canopy sand canvas',(.64,.53,.33),.90)
    for x in [-1.6,1.6]:
        for y in [.65,2.75]:tube('Canopy pole',[(x,y,.14),(x,y,2.73)],.025,steel)
    mesh('Coffee canopy roof',[(-1.8,.43,2.62),(1.8,.43,2.62),(1.8,1.7,2.93),(-1.8,1.7,2.93),(-1.8,2.97,2.62),(1.8,2.97,2.62)],[(0,1,2,3),(3,2,5,4)],canvas,.008)
    slot('coffee_cart_brand',(0,.42,2.48),2.85,.32,'咖啡车品牌与主打饮品','canvas valance sign',(.39,.29,.13))
    for x in [-1.25,1.25]:tube('Brand sign canopy hanger',[(x,.46,2.64),(x,.46,2.70)],.015,steel)
    a_board('coffee_menu',-2.3,.0,.85,1.22,'咖啡菜单与价格',(.035,.055,.035),yaw=8)
    post_sign('coffee_promotion',2.5,1.0,.88,1.30,'限时活动、优惠和点单方式',.60,(.72,.65,.45),yaw=-10)
    h=counter('Coffee preparation side table',2.4,2.5,.75,.66,.98,oak)
    prop('vintage_electric_kettle',2.40,2.55,h+.003,max_size=.30)
    for x in [2.13,2.28,2.43]:cylinder('Paper coffee cup',(x,2.27,h+.07),.035,.14,cream)
    facing_bench(-4.0,2.0,1.8,90)
    prop('metal_trash_can',3.55,3.0,.14,max_size=.75)
    return {'label':'广场移动咖啡车','theme':'车摊品牌、咖啡菜单、促销与点单提示','start':(4.6,-9.3,2.10),'end':(3.6,-8.65,2.04),'target':(-.1,1.8,1.67),'lens':35}

def museum_gallery():
    timber=scanned_material('Museum timber flooring','WoodFloor044',2.0,(.64,.56,.43));room(12,9,4.4,plaster,timber)
    warm=simple('Museum display plinth',(.65,.64,.58),.66)
    slot('exhibition_title',(0,8.95,3.10),5.2,.72,'展览主题、时间与策展信息','wall exhibition graphic',(.68,.65,.55))
    slot('curatorial_text',(-4.1,8.95,1.95),1.35,1.70,'展览前言与背景介绍','wall information panel',(.71,.68,.58))
    slot('visitor_information',(4.0,8.95,2.0),1.35,1.65,'参观指南、展厅分区与注意事项','wall information panel',(.65,.69,.62))
    # Three-dimensional exhibits with correctly scaled bases and individual captions.
    for j,(x,y,aid,size) in enumerate([(-2.9,6.2,'marble_bust_01',.95),(.2,5.0,'bronze_whale_statue',.90),(2.7,6.7,'gothic_statue',1.35)]):
        cube('Museum pedestal',(x-.52,y-.45,.14),(x+.52,y+.45,1.0),warm,.015)
        prop(aid,x,y,1.002,max_size=size,yaw=180 if j==0 else 0)
        slot('exhibit_caption_'+str(j),(x,y-.48,.80),.72,.30,'展品名称、年代、材质与作者','paper label',(.73,.71,.63),primary=False)
        if j==1:
            for xx in [x-.53,x+.53]:cube('Display case side',(xx-.004,y-.46,1.01),(xx+.004,y+.46,1.72),glass,.001)
            for yy in [y-.46,y+.46]:cube('Display case front back',(x-.53,yy-.004,1.01),(x+.53,yy+.004,1.72),glass,.001)
            cube('Display case top',(x-.53,y-.46,1.72),(x+.53,y+.46,1.729),glass,.001)
    post_sign('gallery_floor_guide',-4.3,2.2,1.08,1.35,'展厅地图与参观路线',.65,(.63,.65,.57),yaw=10)
    for x in [-3.5,0,3.5]:
        tube('Gallery lighting track',[(x,-2,4.22),(x,8.6,4.22)],.025,black)
        for y in [2.0,5.0,7.7]:
            cylinder('Gallery light housing',(x,y,4.07),.08,.20,black)
            area('Gallery exhibit lighting',(x,y,3.92),(x,7,1.3),65,(1,.90,.76),(.45,.32))
    area('Museum front soft daylight',(-2,-3,3.3),(0,5,1.4),180,(.88,.94,1),(3.5,2))
    facing_bench(4.6,3.6,2.1,-90,oak)
    # Low museum stanchions surround the tallest sculpture without hiding captions.
    for x in [1.95,3.45]:
        cylinder('Museum stanchion base',(x,5.9,.17),.14,.05,darksteel)
        cylinder('Museum stanchion',(x,5.9,.52),.018,.65,darksteel)
    tube('Exhibit low barrier',[(1.95,5.9,.84),(2.7,5.9,.78),(3.45,5.9,.84)],.015,black)
    return {'label':'博物馆主题展厅','theme':'展览标题、策展前言、展品说明和参观导览','start':(4.0,-7.4,2.05),'end':(3.0,-6.6,2.00),'target':(-.1,5.8,1.95),'lens':31}


BUILDERS={f.__name__:f for f in [market_hall,metro_concourse,parking_lobby,construction_gate,park_trailhead,exhibition_booth,fitness_studio,clinic_waiting,coffee_cart_plaza,museum_gallery]}

BUILDERS={**FIRST_BUILDERS,**BUILDERS}
