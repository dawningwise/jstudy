#!/usr/bin/env python3
"""HWP 5.x 파일에서 본문 텍스트를 꺼낸다 (표 셀 포함, 문단 단위로 한 줄씩).

사용법: ~/.venvs/codex-tools/bin/python -I tools/hwp_text.py 파일.hwp
필요 패키지: olefile
"""
import struct
import sys
import zlib

import olefile

PARA_TEXT = 67  # HWPTAG_BEGIN(16) + 51


def records(data):
    i = 0
    while i + 4 <= len(data):
        hdr = struct.unpack_from("<I", data, i)[0]
        tag, size = hdr & 0x3FF, (hdr >> 20) & 0xFFF
        i += 4
        if size == 0xFFF:
            size = struct.unpack_from("<I", data, i)[0]
            i += 4
        yield tag, data[i:i + size]
        i += size


def para_text(buf):
    out, i = [], 0
    while i + 2 <= len(buf):
        ch = struct.unpack_from("<H", buf, i)[0]
        if ch < 32:
            # 확장/인라인 컨트롤 문자는 8글자(16바이트) 차지, 일반 컨트롤(탭·줄바꿈 등)은 1글자
            if ch in (1, 2, 3, 4, 5, 6, 7, 8, 9, 11, 12, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23):
                if ch == 9:
                    out.append("\t")
                i += 16
                continue
            if ch in (10, 13):
                out.append("\n" if ch == 10 else "")
            i += 2
            continue
        out.append(chr(ch))
        i += 2
    return "".join(out)


def main(path):
    ole = olefile.OleFileIO(path)
    header = ole.openstream("FileHeader").read()
    compressed = bool(struct.unpack_from("<I", header, 36)[0] & 1)
    n = 0
    while ole.exists(f"BodyText/Section{n}"):
        data = ole.openstream(f"BodyText/Section{n}").read()
        if compressed:
            data = zlib.decompress(data, -15)
        for tag, payload in records(data):
            if tag == PARA_TEXT:
                t = para_text(payload).strip()
                if t:
                    print(t)
        n += 1


if __name__ == "__main__":
    main(sys.argv[1])
