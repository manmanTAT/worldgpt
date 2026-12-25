def torus(name,loc,major,minor,mat,rot=(math.pi/2,0,0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=major,minor_radius=minor,major_segments=64,minor_segments=12,location=loc,rotation=rot)
    o=bpy.context.object;o.name=name;o.data.materials.append(mat)
    for p in o.data.polygons:p.use_smooth=True
    return o

def area(name,loc,target,power,col=(1,.94,.86),size=(2,2)):
    d=bpy.data.lights.new(name,'AREA');d.energy=power;d.color=col;d.shape='RECTANGLE';d.size,d.size_y=size
    o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
    # Synthetic fill panels illuminate the room but must not appear through window glass.
    o.visible_camera=False;o.visible_transmission=False;o.visible_glossy=False
    return o

def window(w,depth,z0=1.15,z1=2.65,frame=None):
    frame=frame or wood
    glass=simple('Clear architectural window glass',(.96,.985,1),.025);glass.node_tree.nodes['Principled BSDF'].inputs['Transmission Weight'].default_value=1.0
    cube('Window glass',(-w/2,depth+.06,z0),(w/2,depth+.07,z1),glass,.001)
    for x in [-w/2,0,w/2]:cube('Window mullion',(x-.025,depth-.055,z0-.03),(x+.025,depth+.12,z1+.03),frame)
    for z in [z0,z1]:cube('Window horizontal rail',(-w/2-.035,depth-.055,z-.025),(w/2+.035,depth+.12,z+.025),frame)
    cube('Window sill',(-w/2-.11,depth-.22,z0-.065),(w/2+.11,depth+.14,z0-.025),frame,.007)
    area('Daylight through window',(0,depth+.4,(z0+z1)/2),(0,depth/2,.7),65,(.79,.88,1),(w,z1-z0))

def tabletop(name,x,y,w,d,z,mat=wood):
    cube(name+' top',(x-w/2,y-d/2,z-.035),(x+w/2,y+d/2,z),mat,.008)
    for xx in [x-w/2+.06,x+w/2-.06]:
        for yy in [y-d/2+.06,y+d/2-.06]:cube(name+' leg',(xx-.025,yy-.025,.02),(xx+.025,yy+.025,z-.035),mat,.004)

def pendant(x,y,z,power=55):
    tube('Lamp cable',[(x,y,3.08),(x,y,z+.22)],.004,black)
    # Open spun metal shade; visible real bulb below it.
    n=48;vv=[]
    for r,zz in [(.06,z+.22),(.23,z),(.23,z-.018)]:
        vv.extend((x+r*math.cos(i*math.tau/n),y+r*math.sin(i*math.tau/n),zz) for i in range(n))
    ff=[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in [0,1] for i in range(n)]
    mesh('Pendant shade',vv,ff,darksteel,.002)
    area('Pendant practical',(x,y,z-.03),(x,y,.6),power,(1,.77,.48),(.25,.25))

def curtains(depth,width):
    linen=simple('Natural linen',(.66,.60,.49),.94)
    for side in [-1,1]:
        vv=[];ff=[];n=32
        for i in range(n+1):
            x=side*(width/2+.05)+i*.45/n-.225
            for z in [1.03,2.82]:vv.append((x,depth-.18+.035*math.sin(i*math.pi/4),z))
        for i in range(n):ff.append((i*2,i*2+1,i*2+3,i*2+2))
        mesh('Gathered window curtain',vv,ff,linen,.001)
    tube('Curtain pole',[(-width/2-.35,depth-.18,2.86),(width/2+.35,depth-.18,2.86)],.013,steel)