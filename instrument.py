"""Trace the speed controller and video cutoff in disposable build copies."""
import sys
import build

original_prepare = build.prepare

def patch(src, match, change):
    data = src.read_bytes()
    assert data.count(match.encode()) == 1, match
    src.write_bytes(data.replace(match.encode(), change.encode()))

def traced(work):
    folder = original_prepare(work)
    src = folder / 'TsReader/source'
    cutoff = 'if ((fTime > (ForcePresent ? -1.0 : -0.3))'
    patch(src / 'VideoPin.cpp', cutoff, r'''
            static FILE* trace = fopen("pin.csv", "w");
            if (trace && !(fTime > stallPoint && m_sampleCount > 10 && fTime < demux.m_dVidPTSJumpLimit + 1.0))
            {
                fprintf(trace, "%.6f,%.6f,%d,%d,%d,%d\n", clock, fTime,
                        buffer->GetVideoServiceType() == SERVICE_TYPE_VIDEO_HEVC, ForcePresent,
                        fTime <= (ForcePresent ? -1.0 : -0.3), fTime >= demux.m_dVidPTSJumpLimit + 1.0);
            }
            ''' + cutoff)
    reader = src / 'TsReader.cpp'
    demux = src / 'DeMultiplexer.cpp'
    loop = 'm_prefetchLoopDelay = (DWORD)(min(PF_LOOP_DELAY_MAX, min(vidSampDurPrefetch, audSampDurPrefetch)));'
    patch(demux, loop, loop + r'''
    if (!GetEnvironmentVariableA("TS_BASELINE", NULL, 0) && !m_filter.IsRTSP() &&
        !m_filter.IsLiveTV() && !m_filter.IsTimeShifting() && GetVideoServiceType() == SERVICE_TYPE_VIDEO_HEVC)
        m_prefetchLoopDelay = PF_LOOP_DELAY_MIN;
    ''')
    patch(demux, 'sizeRead += sizeReadTemp;', r'''
      sizeRead += sizeReadTemp;
      static FILE* reads = fopen("reads.csv", "w");
      if (reads) {
        fprintf(reads,"%llu,%lu,%d,%d,%d\n",GetTickCount64(),pfLoopDelay,sizeReadTemp,
            GetAudioBufferCnt(),GetVideoBufferCnt());
      }''')
    patch(reader, 'DeltaCompensation(playSpeedAdjustInPPM);', r'''
        DeltaCompensation(playSpeedAdjustInPPM);
        static FILE* traceSpeed = fopen("speed.csv", "w");
        if (traceSpeed) {
            REFERENCE_TIME mediaNow = 0;
            GetMediaPosition(&mediaNow);
            fprintf(traceSpeed,"%lld,%llu,%d,%.8f,%lld,%lld,%d,%lu\n",mediaNow,GetTickCount64(),
                m_AutoSpeedAdjust,GetAudioPin()->GetAudioPresToRefDiff(),playSpeedAdjustInPPM,
                GetCompensation().m_time,m_bStreamCompensated,timeNow-m_lastPauseRun);
        }''')
    return folder

build.prepare = traced
build.build(sys.argv[1])
