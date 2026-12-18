// Measure compressed sample delivery with a DirectShow reference clock.
// Use LAV for video and log compressed audio. Use only on a disposable test runner.
#include <streams.h>
#include <atlbase.h>
#include <cstdio>

static const CLSID reader = {0xb9559486,0xe1bb,0x45d3,{0xa2,0xa2,0x9a,0x7a,0xfe,0x49,0xb2,0x3f}};
#define HR(expr) do { HRESULT result=(expr); if(FAILED(result)){printf("%s failed %08lx\n",#expr,result); return 1;} } while(0)
static ULONGLONG epoch;
class Sink final : public CBaseRenderer {
public:
    FILE *out;
    int count=0;
    Sink(HRESULT* hr,const char* path):CBaseRenderer(CLSID_NULL,L"Sample logger",nullptr,hr) {
        out=fopen(path,"w");
        if(!out) *hr=E_FAIL;
        else fprintf(out,"wall_ms,pts_100ns,bytes,discontinuity,sync,clock_100ns\n");
    }
    ~Sink() { if(out) fclose(out); }
    HRESULT CheckMediaType(const CMediaType*) override {return S_OK;}
    HRESULT DoRenderSample(IMediaSample* sample) override {
        REFERENCE_TIME start=0,end=0;
        if(FAILED(sample->GetTime(&start,&end))) start=-1;
        REFERENCE_TIME now=0;
        if(m_pClock) m_pClock->GetTime(&now);
        fprintf(out,"%llu,%lld,%ld,%d,%d,%lld\n",GetTickCount64()-epoch,start,
            sample->GetActualDataLength(),sample->IsDiscontinuity()==S_OK,sample->IsSyncPoint()==S_OK,now);
        if(++count%100==0) fflush(out);
        return S_OK;
    }
};
int run(const wchar_t* path) {
    CComPtr<IGraphBuilder> graph;
    CComPtr<IBaseFilter> src;
    HR(graph.CoCreateInstance(CLSID_FilterGraph));
    HR(src.CoCreateInstance(reader));
    HR(graph->AddFilter(src,L"TsReader"));
    CComQIPtr<IFileSourceFilter> file(src);
    if(!file) return 2;
    HR(file->Load(path,nullptr));
    CComPtr<IEnumPins> pins;
    HR(src->EnumPins(&pins));
    Sink* sinks[2];
    for(int i=0;i<2;i++){
        CComPtr<IPin> pin;
        if(pins->Next(1,&pin,nullptr)!=S_OK) return 3;
        HRESULT hr=S_OK;
        sinks[i]=new Sink(&hr,i?"video.csv":"audio.csv");
        HR(hr);
        CComPtr<IBaseFilter> sink(static_cast<IBaseFilter*>(sinks[i]));
        HR(graph->AddFilter(sink,i?L"Video sink":L"Audio sink"));
        if(i==0) {
            HR(graph->ConnectDirect(pin,sinks[i]->GetPin(0),nullptr));
        } else {
            const CLSID lav={0xEE30215D,0x164F,0x4A92,{0xA4,0xEB,0x9D,0x4C,0x13,0x39,0x0F,0x9F}};
            CComPtr<IBaseFilter> decoder;
            HR(decoder.CoCreateInstance(lav));
            HR(graph->AddFilter(decoder,L"LAV Video Decoder"));
            CComPtr<IEnumPins> dp;
            HR(decoder->EnumPins(&dp));
            CComPtr<IPin> input,output;
            while(true){
                CComPtr<IPin> p;
                if(dp->Next(1,&p,nullptr)!=S_OK) break;
                PIN_DIRECTION dir;
                HR(p->QueryDirection(&dir));
                if(dir==PINDIR_INPUT && !input) input=p;
                if(dir==PINDIR_OUTPUT && !output) output=p;
            }
            if(!input || !output) return 7;
            HR(graph->ConnectDirect(pin,input,nullptr));
            HR(graph->ConnectDirect(output,sinks[i]->GetPin(0),nullptr));
            CMediaType decoded;
            HR(output->ConnectionMediaType(&decoded));
            printf("Decoded video subtype %08lx\n",decoded.subtype.Data1);
        }
        CMediaType mt;
        HR(pin->ConnectionMediaType(&mt));
        if(mt.majortype!=(i?MEDIATYPE_Video:MEDIATYPE_Audio)) return 4;
        printf("Connected pin %d subtype %08lx\n",i,mt.subtype.Data1);
    }
    CComQIPtr<IMediaControl> control(graph);
    CComQIPtr<IMediaEvent> events(graph);
    CComQIPtr<IMediaFilter> media(graph);
    HR(media->SetSyncSource(nullptr));
    HR(graph->SetDefaultSyncSource());
    epoch=GetTickCount64();
    HR(control->Run());
    long code=0;
    HRESULT status=events->WaitForCompletion(270000,&code);
    HR(control->Stop());
    printf("elapsed=%llu ms, status=%08lx, event=%ld, audio=%d, video=%d\n",
        GetTickCount64()-epoch,status,code,sinks[0]->count,sinks[1]->count);
    for(auto s:sinks) fflush(s->out);
    return code==EC_COMPLETE && sinks[0]->count && sinks[1]->count ? 0:5;
}
int wmain(int argc,wchar_t** argv){
    if(argc!=2) return 6;
    HR(CoInitializeEx(nullptr,COINIT_MULTITHREADED));
    int result=run(argv[1]);
    CoUninitialize();
    return result;
}
