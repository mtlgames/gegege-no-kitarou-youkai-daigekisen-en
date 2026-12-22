# Archives, compression, free space

Tool: `tools/pak.py` (run it to unpack everything to `work/unpacked/`).

## PAK (verified: `test_pack_is_identical` rebuilds all 14 archives byte for byte)

`u32 count`, `"2.01"`, 8 zero bytes, then `count` x 16 bytes: `u32 offset, u32 unpacked size, u32 stored size, u32 flag`.
Entries are zero-padded to 4 bytes. Flag `0x80000000` = plain, `0` = compressed.

## Compression (verified: every entry unpacks to its declared size; recompress round trip in `tests/test_pak.py`)

Okumura LZSS, software-decoded: `u32` length of the rest, flag bytes read from the low bit (1 = literal), 4 KiB ring
that starts at `0xFEE` filled with zeros. Only `STGDATA`, `HITDATA`, `OYAJIBATH` and `CUTINDATA` use it.

Our packer does not reproduce the original compressed bytes (0 of 32 sampled entries equal, sizes within about 0.1%), so
`build.py` keeps the stored bytes of every entry it does not edit. That is what makes the unedited build identical
(`tests/test_identity.py`).

The flag is per entry, so an edited entry can be stored plain. Guess: the loader honours the flag in every archive; try one before relying on it.

## Free space

- ROM: used size `0x16AB0E0` of 32 MiB; the last `0x954F20` bytes (9.3 MiB) are all `0xFF` (verified: `test_rom_tail_is_free`).
  Files move freely: `ndsrom.save` rewrites the file table. A larger `MSG.PAK` was read correctly by the proof ROM.
- RAM: an archive entry is allocated at its unpacked size from the heap at `020CBC00`. How far the heap lets the text grow is not
  measured: watch it in phase 5 with the longest area entry (10, 7604 bytes).
- ARM9: no free range claimed yet. The proportional mode needs none.

## Entry tables in ARM9 (verified: `tools/nitro.py` renders through them)

- Backgrounds: `0207BC6C`, 89 rows of 3 x `s32`: NCGR, NCLR, NSCR entry.
- Sprites: `0207E368`, 546 rows of 2 x `u32`: cell entry, palette entry.
- The archives also hold screens no row uses, some from the developer's Digimon game. Never shown (guess: no table row).
