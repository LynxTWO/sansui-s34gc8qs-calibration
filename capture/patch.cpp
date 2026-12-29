#define NOMINMAX
#include <windows.h>
#include <d3d11_1.h>
#include <dxgi1_6.h>
#include <wrl/client.h>
#include <cmath>
#include <initializer_list>
#include <cstdio>
using Microsoft::WRL::ComPtr;
static HWND win;
static bool stopped=false;
static int width, height;
static ComPtr<ID3D11Device> dev;
static ComPtr<ID3D11DeviceContext1> ctx;
static ComPtr<IDXGISwapChain3> chain;
static ComPtr<ID3D11RenderTargetView> view;
static LRESULT CALLBACK proc(HWND h,UINT msg, WPARAM w,LPARAM l){
    if(msg==WM_CLOSE || (msg==WM_KEYDOWN && w==VK_ESCAPE)){stopped=true; ShowWindow(h,SW_HIDE);return 0;}
    if(msg==WM_SETCURSOR){SetCursor(nullptr);return TRUE;}
    return DefWindowProcW(h,msg,w,l);
}
#define CHECK(x) do{HRESULT hr=(x); if(FAILED(hr)){fprintf(stderr,"line %d: HRESULT %08lx\n",__LINE__,(long)hr);return __LINE__;}}while(0)
extern "C" __declspec(dllexport) int pump(){
    MSG m;
    while(PeekMessageW(&m,nullptr,0,0,PM_REMOVE)){TranslateMessage(&m);DispatchMessageW(&m);}
    return stopped?1:0;
}
extern "C" __declspec(dllexport) int start(){
    SetThreadDpiAwarenessContext(DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2);
    width=GetSystemMetrics(SM_CXSCREEN); height=GetSystemMetrics(SM_CYSCREEN);
    if(width!=3440 || height!=1440 || GetSystemMetrics(SM_CMONITORS)!=1)return 1;
    auto inst=GetModuleHandleW(nullptr);
    WNDCLASSW wc={};wc.lpfnWndProc=proc;wc.hInstance=inst;wc.lpszClassName=L"SansuiHDRPatch";
    if(!RegisterClassW(&wc))return 2;
    win=CreateWindowExW(WS_EX_TOPMOST|WS_EX_TOOLWINDOW,wc.lpszClassName,L"HDR white measurement - Esc to stop",
        WS_POPUP,0,0,width,height,nullptr,nullptr,inst,nullptr);
    if(!win)return 3;
    ComPtr<ID3D11DeviceContext> ctx0;
    CHECK(D3D11CreateDevice(nullptr,D3D_DRIVER_TYPE_HARDWARE,nullptr,0,nullptr,0,D3D11_SDK_VERSION,&dev,nullptr,&ctx0));
    CHECK(ctx0.As(&ctx));
    ComPtr<IDXGIDevice> dx; CHECK(dev.As(&dx));
    ComPtr<IDXGIAdapter> gpu; CHECK(dx->GetAdapter(&gpu));
    ComPtr<IDXGIFactory2> fac; CHECK(gpu->GetParent(IID_PPV_ARGS(&fac)));
    DXGI_SWAP_CHAIN_DESC1 opt={};
    opt.Format=DXGI_FORMAT_R16G16B16A16_FLOAT;opt.Width=width;opt.Height=height;
    opt.SampleDesc.Count=1;opt.BufferUsage=DXGI_USAGE_RENDER_TARGET_OUTPUT;
    opt.BufferCount=2;opt.SwapEffect=DXGI_SWAP_EFFECT_FLIP_DISCARD;
    opt.AlphaMode=DXGI_ALPHA_MODE_IGNORE;
    ComPtr<IDXGISwapChain1> sc;
    CHECK(fac->CreateSwapChainForHwnd(dev.Get(),win,&opt,nullptr,nullptr,&sc));
    CHECK(sc.As(&chain));
    UINT support=0;
    auto linear=DXGI_COLOR_SPACE_RGB_FULL_G10_NONE_P709;
    CHECK(chain->CheckColorSpaceSupport(linear,&support));
    if(!(support&DXGI_SWAP_CHAIN_COLOR_SPACE_SUPPORT_FLAG_PRESENT))return 4;
    CHECK(chain->SetColorSpace1(linear));
    ComPtr<ID3D11Texture2D> buffer; CHECK(chain->GetBuffer(0,IID_PPV_ARGS(&buffer)));
    CHECK(dev->CreateRenderTargetView(buffer.Get(),nullptr,&view));
    ComPtr<IDXGIOutput> output;CHECK(chain->GetContainingOutput(&output));
    ComPtr<IDXGIOutput6> out;CHECK(output.As(&out));
    DXGI_OUTPUT_DESC1 desc={};CHECK(out->GetDesc1(&desc));
    printf("Output color space %u, bits %u, advertised min/peak/full %.4f/%.2f/%.2f nits\n",
        desc.ColorSpace,desc.BitsPerColor,desc.MinLuminance,desc.MaxLuminance,desc.MaxFullFrameLuminance);
    fflush(stdout);
    if(desc.ColorSpace!=DXGI_COLOR_SPACE_RGB_FULL_G2084_NONE_P2020)return 5;
    ShowWindow(win,SW_SHOW);
    return pump();
}
extern "C" __declspec(dllexport) int drawrgb(float red,float green,float blue,int percent){
    if(!chain || pump() || (percent!=10 && percent!=100))return 6;
    for(float v : {red,green,blue})
        if(!std::isfinite(v) || v < -250 || v > 1000)return 6;
    const float white[]={red/80.f,green/80.f,blue/80.f,1},black[]={0,0,0,1};
    const int x=(int)std::lround(width*(1-std::sqrt(percent/100.))/2);
    const int y=(int)std::lround(height*(1-std::sqrt(percent/100.))/2);
    const D3D11_RECT r={x,y,width-x,height-y};
    for(int i=0;i<4;++i){
        if(percent==100)ctx->ClearRenderTargetView(view.Get(),white);
        else{ctx->ClearRenderTargetView(view.Get(),black);ctx->ClearView(view.Get(),white,&r,1);}
        CHECK(chain->Present(1,0));
    }
    return pump();
}
extern "C" __declspec(dllexport) int draw(float signal,int percent){
    if(signal<0)return 6;
    return drawrgb(signal,signal,signal,percent);
}
extern "C" __declspec(dllexport) void finish(){
    if(win)ShowWindow(win,SW_HIDE);
    view.Reset();chain.Reset();ctx.Reset();dev.Reset();
    if(win)DestroyWindow(win);win=nullptr;
}
