"""Run against a 56 MiB lab fixture. Build a synthetic FAT32 partition in memory only."""
from pathlib import Path
import sys
import struct
import inventory as qa

raw = Path(sys.argv[1]).read_bytes()
esp = qa.gpt(raw)[1][qa.ESP]
assert (esp[1] - esp[0] + 1) == 114688
source = qa.fat_efi(raw, esp)
source_bytes = raw[slice(source[0], sum(source))]
old_fat = qa.word(raw, esp[0] * 512 + 36)
for fat_size in (892, 1012, 1024):
    # Grow the in-memory partition and both FATs. Keep the chain and EFI identical.
    blocks = 131072
    boot = esp[0] * 512
    start = boot + 32 * 512
    data = bytearray((esp[0] + blocks) * 512)
    data[:start] = raw[:start]
    for header in (boot, boot + 6 * 512):
        struct.pack_into("<II",data,header+32,blocks,fat_size)
    for i in range(2):
        where = start + i * fat_size * 512
        data[where:where+old_fat*512] = raw[start:start+old_fat*512]
    pos = start + 2 * fat_size * 512
    replaced = start + 2 * old_fat * 512
    data[pos:pos+sum(source)-replaced] = raw[replaced:sum(source)]
    part = esp[0], esp[0] + blocks - 1
    location = qa.fat_efi(data, part)
    assert source_bytes == data[slice(location[0], sum(location))]
    if fat_size == old_fat:
        qa.reject(lambda: qa.update_capacity(data, part, location[1]), 'FAT32 does not cover')
        print("64 MiB with an unchanged 892-sector FAT correctly rejected")
    else:
        summary = qa.update_capacity(data, part, location[1])
        assert summary["room_for_three_efi_copies"]
        assert "installer" in qa.parcel(data, location)
        print("64 MiB synthetic geometry, sectors per FAT", fat_size, summary)
    del data
