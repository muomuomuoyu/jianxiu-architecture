# 供专用渲染子进程加载。只设置当前进程环境，不改变 Windows 与 Blender 的全局设置。
$ErrorActionPreference='Stop'
$env:OPENBLAS_NUM_THREADS='1'
$env:OIDN_DEVICE_CUDA='0'
$env:OIDN_DEVICE_HIP='0'
$env:OIDN_DEVICE_SYCL='0'
$env:OIDN_NUM_THREADS='6'
$env:MKL_NUM_THREADS='1'
$root='D:\AppCaches\JianXiu\Architecture\V14-local'
$env:TEMP="$root\temp";$env:TMP=$env:TEMP;$env:TMPDIR=$env:TEMP
$env:BLENDER_USER_RESOURCES="$root\blender";$env:BLENDER_USER_CONFIG="$root\blender\config";$env:BLENDER_USER_DATAFILES="$root\blender\datafiles"
$env:BLENDER_USER_SCRIPTS="$root\blender\scripts";$env:BLENDER_USER_EXTENSIONS="$root\blender\extensions";$env:BLENDER_USER_CACHE="$root\cache"
$env:XDG_CACHE_HOME="$root\cache";$env:CUDA_CACHE_PATH="$root\cuda";$env:OPTIX_CACHE_PATH="$root\optix";$env:__GL_SHADER_DISK_CACHE_PATH="$root\gl";$env:LOCALAPPDATA="$root\local";$env:APPDATA="$root\roaming"
$env:PYTHONDONTWRITEBYTECODE="1";$env:PYTHONUTF8='1';$env:PYTHONPYCACHEPREFIX="$root\pycache";$env:OPENCV_TEMP_PATH=$env:TEMP

foreach ($name in 'temp','render','logs','work','optix','cuda','pycache','gl','cache','local','roaming','blender','blender\config','blender\scripts','blender\extensions','blender\datafiles'){
 [void][System.IO.Directory]::CreateDirectory((Join-Path $root $name))
}
$env:PIP_DISABLE_PIP_VERSION_CHECK='1';$env:PIP_CACHE_DIR="$root\cache";$env:NVIDIA_SHADER_CACHE_PATH="$root\cuda"
