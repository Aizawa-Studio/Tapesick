"""Rebuild in an empty UE 5.8 folder using the FBX and Textures next to this file."""
from pathlib import Path
import unreal as u
root=Path(__file__).resolve().parent
target='/Game/WS_Roof300_Test01'
lib=u.EditorAssetLibrary
edit=u.MaterialEditingLibrary
tools=u.AssetToolsHelpers.get_asset_tools()
if lib.does_directory_exist(target) and lib.list_assets(target,recursive=True):
    raise RuntimeError('Refusing to overwrite '+target)
def setp(obj,**attrs):
    for k,v in attrs.items():obj.set_editor_property(k,v)
    return obj
def store(a):
    assert lib.save_loaded_asset(a,False),a.get_name()
    return a
def load_file(f,options=None):
    assert f.is_file(),f
    task=setp(u.AssetImportTask(),automated=True,save=False,replace_existing=False,
              filename=str(f),destination_path=target)
    if options:task.set_editor_property('options',options)
    tools.import_asset_tasks([task])
    results=task.get_objects()
    assert len(results)==1 and results[0],str(results)
    return results[0]
def color(rgb):return u.LinearColor(*[((n/255+.055)/1.055)**2.4 for n in rgb],1)
def node(kind,x,y,**attrs):
    return setp(edit.create_material_expression(master,getattr(u,'MaterialExpression'+kind),x,y),**attrs)
def pin(t):return t if isinstance(t,tuple) else (t,'')
def wire(src,dest,slot=''):
    n,out=pin(src)
    assert edit.connect_material_expressions(n,out,dest,slot),(n,out,dest,slot)
def op(kind,x,y,a,b=None):
    t=node(kind,x,y)
    for label,arg in [('A',a),('B',b)]:
        if arg is None:continue
        if isinstance(arg,(int,float)):t.set_editor_property('const_'+label.lower(),float(arg))
        else:wire(arg,t,label if b is not None else '')
    return t
def mul(x,y,a,b):return op('Multiply',x,y,a,b)
def add(x,y,a,b):return op('Add',x,y,a,b)
def sat(x,y,a):return op('Saturate',x,y,a)
def mix(x,y,a,b,f):
    n=op('LinearInterpolate',x,y,a,b)
    wire(f,n,'Alpha')
    return n
scalars={}
vectors={}
def scalar(key,val,hi,x,y):
    scalars[key]=val
    return node('ScalarParameter',x,y,parameter_name=key,default_value=val,
                slider_min=0.,slider_max=hi,group='Roof')
def tint(key,rgb,x,y):
    vectors[key]=color(rgb)
    return node('VectorParameter',x,y,parameter_name=key,default_value=vectors[key],group='Roof colours')
def finish(source,prop):
    t,channel=pin(source)
    assert edit.connect_material_property(t,channel,getattr(u.MaterialProperty,'MP_'+prop))
def sample(key,uv,x,y,normal=False):
    a=load_file(root/'Textures'/('T_WS_Roof300_'+key+'.png'))
    tc=u.TextureCompressionSettings
    setp(a,compression_settings=tc.TC_NORMALMAP if normal else tc.TC_BC7,srgb=False,virtual_texture_streaming=False)
    store(a)
    st=u.MaterialSamplerType
    tex=node('TextureSample',x,y,texture=a,sampler_type=st.SAMPLERTYPE_NORMAL if normal else st.SAMPLERTYPE_LINEAR_COLOR)
    wire(uv,tex,'UVs')
    return tex
master=tools.create_asset('M_WS_Roof300',target,u.Material,u.MaterialFactoryNew())
# UV0 covers 1.5 x 2.884441. Two repeats across, three down from the ridge.
v=3/2.88444102
uv=node('TextureCoordinate',-4130,-1530,coordinate_index=0,u_tiling=4/3,v_tiling=v)
tile=add(-3800,-1480,uv,node('Constant2Vector',-4130,-1300,r=1/3,g=(1.15222051*v)%1))
detail=sample('Relief',tile,-3450,-1510)
normal=sample('Normal_DX',tile,-1590,1560,True)
# Mirror within the left column of the atlas only: other islands keep their original UVs.
uv1=node('TextureCoordinate',-4730,-210,coordinate_index=1)
u1=node('ComponentMask',-4500,35,r=True,g=False,b=False,a=False)
wire(uv1,u1)
left=sat(-3810,80,mul(-4040,80,op('Subtract',-4260,80,.443,u1),150.))
shift=mul(-4040,-376,uv1,node('Constant2Vector',-4300,-510,r=-1.,g=1.))
flip=add(-3810,-379,shift,node('Constant2Vector',-4070,-612,r=.436113,g=0.))
mirror=scalar('MirrorWeather',0.,1.,-3960,310)
coords=mix(-3340,-235,uv1,flip,mul(-3540,115,mirror,left))
mask=sample('Weather',coords,-3070,-133)
roof=sat(-2350,357,add(-2560,357,mul(-2790,357,(mask,'A'),3.),-1.))
grey=tint('TileColor',[72,71,68],-3130,-1930)
brown=tint('BrownColor',[91,72,57],-3130,-1650)
stone=tint('MortarColor',[68,64,59],-2400,-690)
lichen=tint('LichenColor',[139,139,110],-2650,-1930)
moss=tint('MossColor',[74,80,45],-2050,-1870)
warm=mix(-2750,-1510,grey,brown,(mask,'R'))
species=add(-2740,-516,mul(-3030,-537,(mask,'B'),2.),-1.)
colonies=sat(-2470,-880,mul(-2740,-880,species,-1.))
micro=mul(-2720,-1120,(detail,'G'),scalar('Lichen',1.,2.,-3110,-1060))
fleck=sat(-2260,-1160,mul(-2480,-1120,micro,colonies))
surface=mix(-2300,-1490,warm,lichen,fleck)
tone=mul(-2290,-970,(detail,'R'),2.)
shaded=mul(-2030,-1390,surface,tone)
edge=mul(-1770,-770,stone,add(-2000,-610,.75,mul(-2240,-422,(mask,'R'),.52)))
pigment=mix(-1530,-1190,edge,shaded,roof)
growth=sat(-1720,-277,mul(-1980,-277,species,scalar('Moss',1.,2.,-2300,-188)))
base=mix(-1260,-1240,pigment,moss,growth)
strength=scalar('Dirt',1.,1.5,-2550,85)
soil=mul(-2060,15,strength,(mask,'G'))
dirty=mix(-1510,61,1.,.34,soil)
rain=scalar('Rain',1.,1.,-2540,636)
exposure=mul(-2060,610,rain,(mask,'A'))
wet=mul(-1740,590,exposure,mix(-2060,839,.64,(detail,'A'),roof))
dark=mix(-1450,375,1.,.70,wet)
finish(mul(-600,-700,base,mul(-1090,-293,dirty,dark)),'BASE_COLOR')
ao=mix(-1670,1060,1.,(detail,'B'),roof)
finish(ao,'AMBIENT_OCCLUSION')
dry=scalar('Roughness',.77,1.,-1770,1300)
grain=mul(-1420,848,op('Subtract',-1710,812,tone,1.),.18)
texture=add(-1140,837,grain,mul(-1400,1070,op('OneMinus',-1510,1470,ao),.09))
rough=add(-870,988,dry,mix(-1090,1180,.065,add(-1290,1290,texture,mul(-1600,1802,fleck,.065)),roof))
wetrough=op('Subtract',-642,722,rough,mul(-973,461,wet,.55))
finish(sat(-221,627,mix(-408,710,op('Max',-473,955,wetrough,.185),.68,growth)),'ROUGHNESS')
flat=node('Constant3Vector',-1030,1870,constant=u.LinearColor(0,0,1,1))
gain=mul(-930,1520,roof,scalar('Relief',1.,1.6,-1350,2040))
finish(op('Normalize',-319,1600,mix(-667,1560,flat,normal,gain)),'NORMAL')
edit.recompile_material(master)
store(master)
def instance(label,reverse):
    inst=tools.create_asset('MI_WS_Roof300_'+label,target,u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew())
    edit.set_material_instance_parent(inst,master)
    def override(kind,k,val):
        return setp(kind(),parameter_info=setp(u.MaterialParameterInfo(),name=k),parameter_value=val)
    settings=dict(scalars,MirrorWeather=reverse)
    setp(inst,scalar_parameter_values=[override(u.ScalarParameterValue,k,v) for k,v in settings.items()],
         vector_parameter_values=[override(u.VectorParameterValue,k,v) for k,v in vectors.items()])
    edit.update_material_instance(inst)
    return store(inst)
primary=instance('Rain',0.)
instance('Neighbour',1.)
opts=setp(u.FbxImportUI(),import_as_skeletal=False,import_materials=False,import_textures=False,
          import_animations=False,import_mesh=True,automated_import_should_detect_type=False,
          mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH)
nm=next(getattr(u.FBXNormalImportMethod,k) for k in dir(u.FBXNormalImportMethod)
        if k.replace('_','').endswith('IMPORTNORMALS'))
setp(opts.get_editor_property('static_mesh_import_data'),generate_lightmap_u_vs=False,
     auto_generate_collision=False,build_nanite=True,normal_import_method=nm)
flag='Interchange.FeatureFlags.Import.FBX'
prior=u.SystemLibrary.get_console_variable_bool_value(flag)
try:
    u.SystemLibrary.execute_console_command(None,flag+' 0')
    mesh=load_file(root/'SM_Roof_Slope_300.fbx',opts)
finally:
    u.SystemLibrary.execute_console_command(None,flag+(' 1' if prior else ' 0'))
sub=u.get_editor_subsystem(u.StaticMeshEditorSubsystem) or u.get_default_object(u.StaticMeshEditorSubsystem)
slots=[str(s.material_slot_name) for s in mesh.get_editor_property('static_materials')]
assert sub.get_num_uv_channels(mesh,0)==2 and slots==['M_WS_Roof_DoubleRoman'],slots
mesh.set_material(0,primary)
store(mesh)
u.log('ROOFTEST done '+str(lib.list_assets(target))+' graph nodes: '+str(edit.get_num_material_expressions(master)))
