"""Insert diagnostics in the temporary build only. One graph per test process."""
import sys
import build

original_prepare = build.prepare

def traced(work):
    folder = original_prepare(work)
    src = folder / 'TsReader/source/VideoPin.cpp'
    code = src.read_text(encoding='utf-8')
    match = 'const double lateLimit = (ForcePresent || hevcFile) ? -1.0 : -0.3;'
    assert code.count(match) == 1
    src.write_text(code.replace(match, r'''
            static const bool baseline = GetEnvironmentVariableA("TS_BASELINE", NULL, 0) != 0;
            const double lateLimit = (ForcePresent || (hevcFile && !baseline)) ? -1.0 : -0.3;
            static FILE* trace = fopen("pin.csv", "w");
            if (trace && !(fTime > stallPoint && m_sampleCount > 10 && fTime < demux.m_dVidPTSJumpLimit + 1.0))
            {
                fprintf(trace, "%.6f,%.6f,%d,%d,%d,%d\n", clock, fTime, hevcFile, ForcePresent,
                        fTime <= lateLimit, fTime >= demux.m_dVidPTSJumpLimit + 1.0);
            }
'''), encoding='utf-8')
    return folder

build.prepare = traced
build.build(sys.argv[1])
