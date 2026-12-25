"""Real 3D context beyond windows; shared primitives, independent exterior layouts."""
import math

def build_exterior(ns,depth,style):
    cube,prop,simple,tube,area=[ns[k] for k in ['cube','prop','simple','tube','area']]
    scanned=ns['scanned_material'];steel=ns['steel'];wood=ns['wood']
    palette={'laundry':(.66,.68,.63),'bookshop':(.66,.43,.29),'office':(.51,.57,.59),'home_dining':(.76,.69,.56),'kitchen':(.62,.65,.59)}
    wall=scanned('Exterior weathered plaster','Plaster004',2.6,palette[style])
    ground=scanned('Exterior paving','Concrete042A',1.5,(.48,.49,.45))
    trim=simple('Exterior stone window trim',(.48,.48,.42),.75)
    pane=simple('Opposite building dark window glass',(.055,.105,.135),.17,.20)
    dark=simple('Recessed window interior',(.018,.026,.03),.9)
    curb=simple('Courtyard concrete curb',(.38,.40,.37),.85)
    fy=depth+(7.0 if style=='office' else 5.8)
    cube('Outdoor paved ground',(-12,depth+.16,-.13),(12,fy+2,-.035),ground,.005)
    # Full-depth opposite building. Window recesses project in front of its facade.
    cube('Opposite building',(-11,fy,0),(11,fy+2,8.5),wall,.012)
    cube('Exterior plinth',(-11,fy-.06,0),(11,fy+.01,.55),curb,.005)
    for floor,z in enumerate([1.45,4.35,7.0]):
        for x in [-8,-5,-2,1,4,7,10]:
            w=1.25 if style!='office' else 1.8;h=1.55 if floor<2 else 1.0
            cube('Opposite window recess',(x-w/2-.06,fy-.045,z-.06),(x+w/2+.06,fy-.005,z+h+.06),dark)
            cube('Opposite window glazing',(x-w/2,fy-.065,z),(x+w/2,fy-.05,z+h),pane,.001)
            for xx in [x-w/2,x,x+w/2]:cube('Exterior window vertical',(xx-.024,fy-.11,z-.04),(xx+.024,fy-.02,z+h+.04),trim,.002)
            for zz in [z,z+h]:cube('Exterior window rail',(x-w/2-.04,fy-.11,zz-.024),(x+w/2+.04,fy-.02,zz+.024),trim,.002)
            cube('Exterior sill',(x-w/2-.13,fy-.26,z-.10),(x+w/2+.13,fy+.01,z-.045),trim,.004)
            if style in ['home_dining','bookshop'] and floor==1:
                cube('Small balcony slab',(x-.88,fy-.70,z-.2),(x+.88,fy+.1,z-.1),curb,.008)
                tube('Balcony handrail',[(x-.85,fy-.65,z+.64),(x+.85,fy-.65,z+.64)],.016,steel)
                for i in range(9):tube('Balcony rail',[(x-.8+i*.2,fy-.65,z-.1),(x-.8+i*.2,fy-.65,z+.64)],.008,steel)
    for z in [3.45,6.45]:cube('Facade floor band',(-11,fy-.09,z),(11,fy+.02,z+.08),trim,.003)
    for x in [-3.55,5.50]:tube('Exterior drainpipe',[(x,fy-.19,.12),(x,fy-.19,8.4)],.035,steel)
    # Foreground outdoor layers make parallax visible through the window.
    if style in ['home_dining','bookshop','office']:
        prop('tree_small_02',-1.65,depth+3.0,-.025,max_size=4.6,yaw=25)
        prop('planter_box_01',1.85,depth+1.9,-.025,max_size=1.15)
        prop('shrub_02',1.85,depth+1.9,.37,max_size=1.25)
    else:
        prop('exterior_aircon_unit',-1.10,fy-.38,3.20,max_size=.85,yaw=180)
        prop('exterior_aircon_unit',2.15,fy-.38,3.20,max_size=.85,yaw=180)
        prop('planter_box_01',-1.2,depth+2.1,-.025,max_size=1.10)
        prop('shrub_03',-1.2,depth+2.1,.36,max_size=1.4)
        tube('Service cable',[(-8,fy-.22,3.90),(0,fy-.38,3.63),(8,fy-.22,3.90)],.009,ns['black'])
    # A low boundary marks yard depth without closing the view.
    for x in [-4+i*.5 for i in range(17)]:tube('Courtyard fence post',[(x,depth+1.15,0),(x,depth+1.15,.91)],.014,steel)
    tube('Courtyard fence handrail',[(-4,depth+1.15,.92),(4,depth+1.15,.92)],.021,steel)
    area('Exterior broad daylight',(0,depth+1.0,7.5),(0,fy,3.3),950,(.94,.97,1),(9,5))
    return {'style':style,'opposite_facade_y':fy,'ground_and_building':True,'window_context':'modeled building windows, sills, drainage, foreground plants and courtyard fence; no backdrop image'}
