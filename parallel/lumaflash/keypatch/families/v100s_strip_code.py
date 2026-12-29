"""Thumb code generated from devices/v100s/gr_controls/groups.c with rebuild.py.

Only the original Gr implementation, no firmware image or user configuration.
Regenerate with arm-none-eabi-gcc 14.2.1 -Os. Do not edit by hand.
"""

SOURCE_SHA256 = "616b245e3cda5822313709322f44d1e0195468f431089983be22775c1b4b2f46"
CODE_SHA256 = "99d455af0e9011aca7b5e9b3568b8e76e6fe4ac8d86d9e166b376152525e35c4"
START = 0x080e0000
ENTRIES = {
    "gr_deferred": 0x080e0b00,
    "gr_mount": 0x080e0b18,
}
CODE = bytes.fromhex(
    "4f f0 00 53 d3 f8 50 06 40 b1 d3 f8 50 36 18 69 00 f0 7e 40 00 f1 26 43 58 42 58 41 70 47 00 00"
    "00 4b 18 47 11 cd 03 08 00 4b 18 47 ad ab 03 08 30 b5 87 b0 04 46 0d 46 14 22 00 21 01 a8 00 f0"
    "57 fd 20 46 00 23 04 4c 2a 46 01 a9 a0 47 08 b1 bd f8 08 00 07 b0 30 bd dd 61 03 08 10 b5 02 68"
    "04 46 10 78 df 28 0e d9 51 78 03 03 89 01 9b b2 01 f4 7c 61 19 43 93 78 03 f0 3f 03 43 ea 01 00"
    "d1 1c 21 60 10 bd bf 28 81 bf 91 1c 52 78 80 01 00 f4 f8 63 8a bf 02 f0 3f 02 51 1c 42 ea 03 00"
    "ef e7 37 b5 05 46 01 91 00 24 01 9b 1b 78 13 b9 20 46 03 b0 30 bd 01 a8 ff f7 d0 ff 01 46 28 46"
    "ff f7 b6 ff 04 44 f0 e7 2d e9 f0 43 8b b0 0c 46 1e 46 19 49 02 93 4f f0 ff 33 cd e9 03 33 bd f8"
    "48 30 ad f8 14 30 90 46 05 46 0d f1 16 03 01 f1 10 02 51 f8 04 0b 43 f8 04 0b 91 42 f9 d1 0a 88"
    "1a 80 d5 f8 20 90 13 9b 1b 78 13 b9 0b b0 bd e8 f0 83 13 a8 ff f7 a2 ff ad f8 04 40 03 46 07 46"
    "01 aa 02 a9 28 46 ad f8 06 80 c8 47 39 46 30 46 ff f7 7e ff 04 44 e6 e7 e0 0e 0e 08 2d e9 f0 47"
    "dd f8 24 90 bd f8 20 a0 1c 46 05 46 0e 46 18 46 49 46 90 46 ff f7 a5 ff 27 89 00 eb d0 70 c7 f3"
    "4e 07 a6 eb 60 01 cd e9 08 a9 23 46 a8 eb 07 02 28 46 bd e8 f0 47 ff f7 a7 bf 09 29 10 b5 03 46"
    "0c 46 05 d9 0a 21 b4 fb f1 f1 ff f7 f6 ff 03 46 0a 22 b4 fb f2 f1 02 fb 11 44 18 46 30 34 1c 70"
    "00 23 00 f8 01 3f 10 bd 13 b5 01 92 4f f4 f0 72 00 92 00 22 08 4c 0b 46 11 46 a0 47 04 46 40 b1"
    "06 4b 4c f2 10 01 98 47 05 4b 42 f2 02 01 20 46 98 47 20 46 02 b0 10 bd 21 5a 04 08 73 aa 03 08"
    "4b a1 03 08 17 4b 93 f8 8c 30 03 2b 27 d1 16 4a d3 7c 03 f0 03 03 02 2b 21 d0 92 f8 ef 30 01 2b"
    "1d d1 4f f0 00 52 d2 f8 50 06 c8 b1 0f 4b 99 69 d2 f8 50 26 91 42 12 d1 0d 4a d9 69 d2 f8 04 26"
    "91 42 0c d1 18 6a 58 b1 93 f8 4c 20 08 2a 06 d8 93 f8 4d 00 03 28 8c bf 00 20 01 20 70 47 00 20"
    "70 47 00 bf 00 03 00 20 00 05 00 20 00 fd 00 10 00 10 00 20 4f f0 00 53 93 f8 35 20 10 06 0e d4"
    "93 f8 31 20 11 07 0a d4 93 f8 36 30 9a 07 06 d4 04 4b 93 f8 9b 00 43 1e 58 42 58 41 70 47 01 20"
    "70 47 00 bf 00 05 00 20 10 b5 04 46 8c 42 08 46 06 d3 94 42 04 d8 01 2b 03 d1 94 42 00 d0 60 1c"
    "10 bd 8c 42 14 bf 04 f1 ff 30 10 46 f8 e7 f0 b5 91 b0 07 46 0d 46 14 46 00 21 30 22 04 a8 1e 46"
    "00 f0 16 fc 18 9b ad f8 00 50 43 f0 7f 43 02 93 bd f8 5c 30 03 93 16 9b ad f8 02 40 01 3e 01 3b"
    "1c 44 35 44 3b 69 ad f8 04 50 ad f8 06 40 6a 46 02 a9 38 46 98 47 11 b0 f0 bd 70 b4 00 2b 03 9c"
    "bd f8 10 50 05 9e 07 dd 00 2c 05 dd cd e9 04 56 03 94 70 bc ff f7 cb bf 70 bc 70 47 2d e9 ff 47"
    "bd f8 30 90 4f f0 01 0a 4f f0 05 08 1f 46 0c 46 15 46 cd e9 01 9a cd f8 00 80 1b 23 02 3a 0d 39"
    "06 46 ff f7 b4 ff 57 b1 1b 23 00 93 cd e9 01 9a 43 46 a5 f1 0d 02 a1 1e 30 46 ff f7 a8 ff 04 b0"
    "bd e8 f0 87 10 b5 0a 30 00 f0 0f 00 04 4b 09 38 98 47 bd e8 10 40 03 4b 4f f4 fa 70 18 47 00 bf"
    "51 4c 01 08 15 51 02 08 0c 4a 00 23 4f f6 0e 41 02 eb 83 00 40 78 50 b1 12 f8 23 00 0f 28 0b d8"
    "12 f8 23 00 21 fa 00 f0 10 f0 01 00 05 d0 01 33 04 2b ed d1 01 20 70 47 00 20 70 47 c0 fc 00 10"
    "02 78 0f 2a 03 46 0e d8 c2 78 02 f0 ff 00 5a b1 da 78 63 2a 07 d8 59 78 d3 29 ca b2 05 d0 d8 2a"
    "11 d0 d1 2a 07 d0 00 20 70 47 98 78 01 28 8c bf 00 20 01 20 70 47 9a 78 02 f0 ff 00 00 2a f3 d0"
    "98 78 64 28 f3 e7 9a 78 11 2a ec d9 f8 e7 00 00 2d e9 f0 47 d0 e9 00 32 93 42 88 b0 04 46 1c d1"
    "df f8 ac 92 d9 f8 20 20 93 42 16 d1 90 f8 08 80 08 f0 7f 08 b8 f1 21 0f 12 d1 a6 4a 00 23 82 f8"
    "d3 30 82 f8 d2 30 a2 f8 d0 30 82 f8 dc 30 82 f8 de 30 c9 f8 20 30 89 f8 4e 30 08 b0 bd e8 f0 87"
    "ff f7 c0 fe 07 46 00 28 f7 d0 ff f7 c9 fd 05 46 00 28 f2 d1 b8 f1 19 0f 40 f0 52 81 d9 f8 20 30"
    "26 69 b3 f9 16 40 df f8 50 82 07 46 04 f1 02 0a 41 f2 4b 39 a9 1c 2b 46 42 f2 04 12 58 f8 04 5f"
    "03 2f 08 bf 4a 46 07 20 cd e9 01 20 eb 1a 4e 22 00 92 04 3b 52 46 30 46 01 37 ff f7 1e ff 05 2f"
    "e8 d1 83 4b 85 4a 93 f8 4c 30 d3 5c 84 4a d3 5c 8d f8 10 30 00 23 8d f8 11 30 7e 4b 93 f8 dc 30"
    "29 34 00 2b 61 d1 04 ab 01 93 4f f6 ff 73 00 93 22 46 7c 4b 24 21 30 46 ff f7 20 fe 75 4b 93 f8"
    "dc 30 00 2b 53 d1 72 4b 93 f8 4d 20 76 4b 53 f8 22 30 01 93 4f f6 ff 75 72 4b 00 95 22 46 81 21"
    "30 46 ff f7 0b fe 00 95 00 23 22 46 dc 21 30 46 ff f7 f4 fe 00 95 01 23 22 46 4f f4 df 71 30 46"
    "ff f7 ec fe 62 4b 93 f8 4d 20 93 f8 4c 10 03 eb 81 03 13 44 01 2a 93 f8 28 50 88 bf 64 21 ed b2"
    "8c bf 69 43 29 46 05 a8 d7 b2 ff f7 06 fe 02 2f 34 bf 25 23 4b 23 03 70 56 4a 00 23 43 70 92 f8"
    "dc 30 00 2b 00 f0 9b 80 92 f8 dc 30 92 f8 d6 50 92 f8 d5 20 df b2 02 3b ed b2 d2 b2 05 2b 60 d8"
    "df e8 03 f0 35 2d 49 5f 07 20 50 4b 9c e7 50 4b af e7 48 4b 93 f8 de 20 01 2a 00 f0 83 80 93 f8"
    "de 10 4c 4a 4c 4b 02 29 08 bf 13 46 01 93 4f f6 ff 73 00 93 22 46 43 4b 40 f2 4d 11 30 46 ff f7"
    "ad fd 3a e7 3b 4b 93 f8 de 20 03 2a 6c d0 93 f8 de 10 42 4a 42 4b 04 29 08 bf 13 46 e6 e7 d3 2a"
    "64 d0 40 4b 40 49 d1 2a 08 bf 0b 46 de e7 31 4b 93 f8 d4 20 d3 b2 09 2a 94 bf 30 33 37 33 db b2"
    "42 f2 47 01 8d f8 16 30 00 23 ad f8 14 10 8d f8 17 30 05 ab ca e7 d3 2a 05 d1 34 4b 34 4a 00 2d"
    "08 bf 13 46 c2 e7 00 23 8d f8 1b 30 d8 2a 05 bf 64 23 5d 43 25 23 4b 23 8d f8 1a 30 0d f1 1a 03"
    "0a e0 00 23 01 2f 8d f8 1b 30 1f d1 19 4b 93 f8 dd 50 01 35 0d f1 1b 03 0a 20 b5 fb f0 f1 00 fb"
    "11 52 30 32 9c 46 03 f8 01 2d 2a 46 09 2a 0d 46 f3 d8 01 2f 11 d0 05 2f 98 d1 54 22 20 21 03 f8"
    "01 1c 03 f8 02 2c ac f1 03 03 8f e7 05 2f cd d1 08 4b 93 f8 d7 50 ed b2 dc e7 53 22 ee e7 00 2f"
    "bb d0 b6 e7 13 4b 81 e7 13 4b 7f e7 13 4b 7d e7 00 fd 00 10 00 fc 00 10 a0 0e 0e 08 d5 0e 0e 08"
    "c4 0e 0e 08 ac fc 05 08 90 0e 0e 08 11 0e 0e 08 0e 0e 0e 08 23 0e 0e 08 18 0e 0e 08 13 0e 0e 08"
    "29 0e 0e 08 3a 0e 0e 08 2d 0e 0e 08 31 0e 0e 08 fd 0d 0e 08 1d 0e 0e 08 3e 0e 0e 08 34 0e 0e 08"
    "a8 f1 04 03 01 2b 3f f6 98 ae 4f f0 00 53 22 69 d3 f8 2c 3a 9a 42 7f f4 90 ae 00 2a 3f f4 8d ae"
    "99 f8 4f 30 03 f0 ff 06 00 2b 7f f4 86 ae b2 f9 08 30 12 89 b2 f5 f0 7f bf f4 7f ae b3 4c 94 f8"
    "4d 10 b8 f1 05 0f c9 b2 2f d1 48 3b 00 22 71 2b 84 f8 4e 20 3f f6 71 ae 94 f8 4c 30 ac 49 c9 5c"
    "ac 4b 93 f8 dc 00 83 f8 d3 20 83 f8 d2 20 a3 f8 d0 20 83 f8 dc 20 83 f8 de 20 00 f0 ff 02 68 b9"
    "01 20 83 f8 dc 00 83 f8 dd 20 93 f8 c1 20 02 f0 ff 04 12 b3 d3 f8 c0 20 c3 f8 d4 20 9b 4b 18 6a"
    "08 b0 bd e8 f0 47 ff f7 2b bc 9a 4a 92 f8 dc 00 00 f0 ff 05 00 28 00 f0 33 81 00 21 b9 2b 84 f8"
    "4e 10 18 d8 82 f8 d3 10 82 f8 d2 10 a2 f8 d0 10 82 f8 dc 10 82 f8 de 10 e0 e7 01 f1 0a 02 02 f0"
    "0f 02 83 f8 d4 20 d3 22 83 f8 d5 20 83 f8 d6 40 83 f8 d7 00 d2 e7 fd 2b 1f d9 b3 f5 ce 7f 34 bf"
    "00 23 01 23 4f f0 00 52 82 4d d2 f8 8c 73 95 f8 dc 20 d0 b2 01 3a 06 2a 03 d8 95 f8 dd 10 03 29"
    "0e d9 00 23 85 f8 d3 30 85 f8 d2 30 a5 f8 d0 30 85 f8 dc 30 85 f8 de 30 b0 e7 4f f0 ff 33 e1 e7"
    "95 f8 d3 40 00 21 85 f8 d3 10 e4 b2 85 f8 d2 10 a5 f8 d0 10 85 f8 de 10 43 b9 01 23 07 22 19 46"
    "ff f7 02 fd c0 b2 85 f8 dc 00 97 e7 05 2a 00 f2 9d 80 df e8 02 f0 03 20 37 5c 79 84 65 4c 03 22"
    "94 f8 dd 00 00 21 ff f7 ef fc c0 b2 84 f8 dd 00 94 f8 dd 30 04 eb 83 03 93 f8 c1 30 00 2b 3f f4"
    "7d af 94 f8 dd 30 04 eb 83 04 5b 4b d4 f8 c0 20 c3 f8 d4 2c 72 e7 58 4d 10 24 4f f6 0e 46 95 f8"
    "d4 0c 0f 22 00 21 ff f7 cf fc c0 b2 85 f8 d4 0c 95 f8 d4 2c 26 fa 02 f2 d2 07 3f f5 5f af 01 3c"
    "ed d1 5b e7 4c 4a 92 f8 d5 1c d3 29 11 d0 92 f8 d5 2c d1 2a 14 bf 02 20 01 20 02 22 00 21 ff f7"
    "b3 fc 45 4b 38 b9 d3 22 83 f8 d5 2c 83 f8 d6 6c 44 e7 00 20 f1 e7 01 28 09 bf d1 22 d8 22 83 f8"
    "d5 2c 32 26 1c bf 83 f8 d5 2c 2a 26 ee e7 3a 4c 94 f8 d5 2c d3 2a 06 d1 94 f8 d6 3c 83 f0 01 03"
    "84 f8 d6 3c 2a e7 94 f8 d5 2c 94 f8 d6 0c d1 2a 08 bf 01 21 4f f0 64 02 18 bf 12 21 ff f7 84 fc"
    "c0 b2 84 f8 d6 0c 19 e7 2b 4c 63 22 94 f8 d7 0c 01 21 ff f7 79 fc c0 b2 84 f8 d7 0c 0e e7 01 33"
    "24 4b 18 bf 24 49 93 f8 dd 20 18 bf d1 f8 d4 1c 03 eb 82 02 05 bf 00 21 82 f8 c1 10 c2 f8 c0 10"
    "02 22 18 bf 01 22 83 f8 de 20 f7 e6 19 4d 0c b9 01 33 01 d1 04 23 3d e7 ff f7 d6 fc 60 b1 85 f8"
    "d3 40 85 f8 d2 40 a5 f8 d0 40 14 4d 05 eb 84 00 ff f7 e6 fc 18 b9 2c b9 0e 4b 03 22 e3 e7 01 34"
    "04 2c f3 d1 0b 4a 23 46 06 e0 02 eb 84 01 91 f8 c1 10 00 29 f0 d1 01 34 04 2c f6 d1 db b2 27 f4"
    "7f 07 82 f8 d3 30 c2 f8 d8 70 c7 e6 00 fd 00 10 d5 0e 0e 08 00 fc 00 10 00 f0 00 10 c0 fc 00 10"
    "a3 f1 fe 02 9d 2a 14 d8 ff f7 04 fc 00 28 7f f4 04 ad 94 f8 4e 30 00 2b 7f f4 ff ac 4f f0 00 53"
    "d3 f8 8c 33 23 f4 7f 03 63 62 01 23 84 f8 4e 30 f3 e4 47 2b 84 f8 4e 50 0c d8 94 f8 4c 30 09 22"
    "01 33 b3 fb f2 f2 02 eb c2 02 9b 1a db b2 84 f8 4c 30 93 e6 b9 2b 05 d8 01 31 01 f0 03 01 84 f8"
    "4d 10 8b e6 94 f8 4c 20 04 eb 82 02 0a 44 b3 f5 ce 7f 0c 4b 92 f8 28 20 5b 5c 38 bf 4f f0 ff 37"
    "3a 44 9a 42 04 db 08 4b 5b 5c 93 42 a8 bf 13 46 06 4a 92 f8 4c 00 02 eb 80 02 0a 44 db b2 82 f8"
    "28 30 6b e6 bc 0e 0e 08 b8 0e 0e 08 00 fd 00 10 00 23 c9 b2 93 42 00 d1 70 47 c1 54 01 33 f9 e7"
    "2d e9 0f 50 00 f0 80 f8 bd e8 0f 50 df f8 04 c0 60 47 00 00 55 dc 09 08 2d e9 0f 50 00 f0 08 f8"
    "bd e8 0f 50 df f8 04 c0 60 47 00 00 0d d4 0b 08 f8 b5 38 22 00 21 2b 48 ff f7 da ff 2a 48 20 22"
    "00 21 ff f7 d5 ff 29 4b 93 f8 8c 30 03 2b 47 d1 27 4a d3 7c 03 f0 03 03 02 2b 41 d0 92 f8 ef 30"
    "01 2b 3d d1 4f f0 00 53 d3 f8 50 36 00 2b 37 d0 20 4b d3 f8 04 26 9a b3 d3 f8 04 06 1e 4b 98 47"
    "11 28 2d d1 1d 4d 00 23 32 24 2a 20 38 21 05 eb 83 02 01 33 09 2b 82 f8 29 40 82 f8 2a 00 82 f8"
    "2b 10 f4 d1 13 4e 52 22 d6 f8 04 06 40 f2 b6 51 ff f7 fa fa 04 46 98 b1 00 23 11 49 11 4f 1a 46"
    "b8 47 20 b9 20 46 bd e8 f8 40 ff f7 2d ba 4f f0 00 53 d3 f8 50 36 ab 61 d6 f8 04 36 eb 61 2c 62"
    "f8 bd 00 bf 18 fd 00 10 c0 fc 00 10 00 03 00 20 00 05 00 20 00 10 00 20 9b b5 03 08 00 fd 00 10"
    "11 04 0e 08 ad a0 03 08 2d e9 f0 41 72 4b 93 f8 d3 30 00 2b 00 f0 95 80 4f f0 00 53 d3 f8 8c 53"
    "ff f7 e0 fa 70 b9 00 20 6b 4c 94 f8 d3 30 3b b1 b0 b9 00 23 84 f8 d3 30 84 f8 d2 30 a4 f8 d0 30"
    "bd e8 f0 81 65 4b 93 f8 4f 30 00 2b eb d1 ff f7 01 fb 00 28 e7 d1 ff f7 d3 f9 80 f0 01 00 e3 e7"
    "94 f8 dc 30 07 2b e4 d1 d4 f8 d8 30 25 f4 7f 05 9d 42 de d1 ff f7 88 fb 00 28 da d0 94 f8 d3 30"
    "00 2b dd d0 94 f8 d3 30 04 2b 05 d8 94 f8 d2 20 94 f8 d3 30 9a 42 08 d3 4f 4b 00 22 83 f8 d3 20"
    "83 f8 d2 20 a3 f8 d0 20 ca e7 b4 f8 d0 30 9b b2 9b b9 49 4c 4a 4e 94 f8 d2 50 ef b2 4f ea 85 08"
    "06 eb 85 05 28 46 ff f7 7b fb 78 b9 84 f8 d3 00 84 f8 d2 00 a4 f8 d0 00 b2 e7 b4 f8 d0 30 01 3b"
    "9b b2 a4 f8 d0 30 00 2b e3 d0 a9 e7 94 f8 d2 30 01 33 db b2 84 f8 d2 30 94 f8 d3 20 93 42 15 bf"
    "a0 44 00 23 98 f8 c3 30 84 f8 d3 30 1d bf 03 eb 83 03 03 eb 83 03 9b 00 84 f8 d2 30 a4 f8 d0 30"
    "2e 4c 01 23 84 f8 4f 30 16 f8 27 00 69 78 aa 78 06 30 00 f0 0f 00 ff f7 15 fb 00 23 84 f8 4f 30"
    "7e e7 26 4c 94 f8 4e 30 00 2b 3f f4 79 af 94 f8 4f 30 03 f0 ff 02 00 2b 7f f4 72 af 84 f8 4e 20"
    "ff f7 40 fa 00 28 3f f4 6b af 4f f0 00 53 62 6a d3 f8 8c 33 23 f4 7f 03 9a 42 7f f4 61 af ff f7"
    "69 fa 00 28 7f f4 5c af ff f7 3a f9 05 46 00 28 7f f4 56 af 94 f8 4c 30 94 f8 4d 10 11 4f de b2"
    "04 eb 83 03 0b 44 c8 b2 93 f8 28 30 79 5c 99 42 da b2 3f f6 45 af 0c 4b 1b 5c 93 42 ff f4 40 af"
    "01 23 84 f8 4f 30 09 4b 19 5c 09 4b 98 5d ff f7 c9 fa 84 f8 4f 50 33 e7 00 fc 00 10 00 fd 00 10"
    "c0 fc 00 10 bc 0e 0e 08 b8 0e 0e 08 c0 0e 0e 08 d5 0e 0e 08 2b 00 e5 85 b3 e9 97 ad 00 4f 46 46"
    "00 54 54 4c 20 2d 2d 00 4f 44 00 31 2f 00 53 54 45 50 00 53 54 4f 50 00 53 41 56 45 00 53 41 56"
    "45 44 00 45 4d 50 54 59 00 52 55 4e 00 44 49 4d 00 4f 4e 00 50 4f 57 45 52 00 43 43 54 00 43 48"
    "45 43 4b 00 4f 4b 00 54 54 4c 00 e6 89 8b e5 8a a8 00 e5 8f 98 e7 84 a6 00 5a 4f 4f 4d 00 e8 87"
    "aa e5 8a a8 00 e9 80 a0 e5 9e 8b e7 81 af 00 4c 45 44 00 e8 b7 9f e9 9a 8f 00 50 52 4f 50 00 46"
    "4c 41 53 48 00 4f 4c 44 00 e7 a1 ae e5 ae 9a 00 6f 0e 0e 08 2d 0e 0e 08 3a 0e 0e 08 7f 0e 0e 08"
    "00 00 00 00 48 00 00 00 ba 00 00 00 fe 00 00 00 9c 01 00 00 e0 01 00 00 01 64 64 64 00 01 12 12"
    "d3 d1 d8 c3 41 42 43 44 45 46 30 31 32 33 34 35 36 37 38 39 00 00 01 02 03 04 05 07 08 09 00 00"
    "00 00 00 00 00 00 00 00 00 00 00 00 ff 00 02 04 00 00 00 00 03 00 00 00 03 00 00 00 58 00 00 00"
    "63 00 00 00 61 00 00 00 03 00 00 00 3a 00 00 00 63 00 00 00 9b 00 00 00 03 00 00 00 f5 00 00 00"
    "63 00 00 00 90 01 00 00 03 00 00 00 4c 00 00 00 63 00 00 00"
)

VARIANTS = {
    "v100c": (
        {
            "gr_deferred": 0x080e0b00,
            "gr_mount": 0x080e0b18,
        },
        "3bc7bc79a6b67af09b86f7a73a6de9d1b571d853617791bb4b85add1a7e681e1",
        bytes.fromhex(
            "78 f9 b8 d1 70 68 83 e4 0d 1f 70 9f d9 07 47 9f f9 e8 69 48 9f 39 71 15 f1 7d e6 de 84 d1 3e f3"
            "40 f6 99 55 23 58 38 d4 57 32 73 fc 9f 8f da 67 0e 46 ea 33 bf 46 ea 33 fb c0 fb cc 3e 48 7d 66"
            "06 9a f4 99 67 8e d8 3e 33 17 46 9f f9 ab 03 23 87 ad ff 68 9f 79 b4 cf 3c da 67 a6 55 9f d9 e0"
            "2f 35 fb cc 1a a3 7d e6 d1 3e f3 68 9f 79 18 f7 99 6f 52 d4 67 0e 46 ea 33 bf 46 ea 33 fb c0 fb"
            "cc 0c e0 3e 33 03 b8 cf 2c 40 74 9f 99 81 cd ff cb 9a 44 62 fa cc 3e e0 3e 33 03 de 3e b3 ff 16"
            "44 9f 39 71 fe 68 9f 79 b4 cf 3c da 67 26 b6 cf 0c 00 12 c3 6f ed"
        ),
    ),
    "v100n": (
        {
            "gr_deferred": 0x080e0b08,
            "gr_mount": 0x080e0b20,
        },
        "1c7e47347a0a6c33cba173f44bcf7cbafd3774a39bb3750c0268e77b1e07cb51",
        bytes.fromhex(
            "78 f9 b8 d1 70 68 83 e4 0d 01 70 9f 59 00 47 9f f9 e3 61 48 9f b9 77 11 66 9f 39 1a 47 9f 79 6f"
            "c4 f0 ee 33 7f 18 e4 7d e6 bb 01 2c 1c c1 c0 fe b2 f6 0c 66 0e 09 6f 50 9f 82 59 5b f3 a2 38 b8"
            "54 84 94 e9 4a 17 44 80 bc f5 48 fd 66 01 60 bf 59 00 dc 6f 16 00 f7 9b f9 c0 fd e6 23 aa 44 f7"
            "9b 59 48 eb 3b 47 8e f6 9d e1 7d 67 43 67 46 8e 44 f7 e1 dc 77 de 03 ef 3b 1f 1d 54 7d 67 19 a2"
            "fb ce ec 54 ea 3b 33 0d 40 df 79 e5 08 ed 3b 6f 00 96 d3 4f 81 f8 0a 10 6b 7c 62 e5 00 f5 a5 15"
            "81 58 0e 88 8d 41 62 d0 3e b4 25 10 7b 01 b1 2d 10 3b 02 31 2f b4 ee f6 03 62 17 ac 7d e7 37 96"
            "83 b1 ef ac 4e 87 be b3 cf 68 df 79 c4 f7 9d 9f 92 dc 77 f6 19 f0 be f3 19 a0 9b 4f e0 ed 3b b7"
            "a0 f4 91 2f 5e 24 d4 77 d6 01 f7 9d b5 e1 7d 67 2d 68 4b cb f3 a2 06 52 4b cb e9 82 1a b4 a5 05"
            "eb 3f 0b 80 fb cf 8a c0 fe f3 11 55 50 ff f9 08 ab 3c b4 ff 2c 47 a0 ff 2c 02 ee 3f 1f 61 85 f4"
            "9f bf 40 fb cf 42 9e 42 68 fd 67 f5 5d 30 9b 40 fd e7 23 a6 58 fb cf 2c 88 3e 74 f5 1a 48 1f 5a"
            "12 d8 87 ee 9d 8e ab 0f ed 03 ec 43 df 20 a9 0f fd f7 17 a4 0f 7d 1a 6f 1f ba 85 ea 7d e8 72 3a"
            "f7 a1 05 89 ee 43 5b a0 f5 a1 7d 50 fa d0 a9 f0 3e b4 11 55 fa d0 47 b1 f4 a1 61 f9 e0 02 b4 6e"
            "1c cc 7d e8 7a 68 9d 0c aa 9b fb 07 69 1f 1a 00 d1 5a 76 dc"
        ),
    ),
    "v100f": (
        {
            "gr_deferred": 0x080e0b08,
            "gr_mount": 0x080e0b20,
        },
        "e0a324c5bf5f12af371d6e6a0cacd6eda55d9491bd7126fea35b6364b980e86e",
        bytes.fromhex(
            "78 f9 b8 d1 70 68 ed d7 31 48 c3 40 18 05 e0 53 13 cc a2 68 e9 a0 50 2a 15 6a ab 75 10 45 68 e1"
            "32 28 2e 55 28 ae e2 ec e8 ec e8 d2 dd c9 59 1c 1c dc 1c 6e 12 37 09 14 ec 90 42 07 45 d7 ee 0e"
            "4e 42 c1 77 97 4b 6c 4b d2 26 10 da a3 ed f0 86 9b ee 96 7b ff ff 39 7f 83 08 33 93 00 33 df d7"
            "1d 33 9b 3e 66 3e 0f 30 f3 e5 98 9b f9 5b 71 33 3f 9c 69 c6 1c cc fc 89 3e 5c 41 a7 51 34 fa 66"
            "83 eb f9 75 c7 e9 f4 75 3b 89 d3 5d 87 9b 09 dc bc 24 dc 4c 84 9b 17 85 9b 59 36 b4 9b b5 68 76"
            "3e 99 da d9 b3 f3 47 65 c6 b8 3d 1d 67 3b bf 78 76 b6 94 b2 73 2a b4 9d e7 63 b2 f3 ec 08 ec fc"
            "38 a1 76 7e 42 4f b7 90 26 92 6a eb 06 b7 74 06 49 23 7b 48 5e 1a ba 84 1c 23 26 72 80 2c c8 d9"
            "5d 41 8e 7c ed fc 55 52 d1 ce b9 21 d8 99 4e ed 3c f1 76 6e 45 b6 33 1d b9 9d eb 78 73 ad af 9d"
            "ab 5d 46 b6 06 da 79 5b d8 b9 e0 d9 79 4b 6e 5a e5 46 be 63 d3 3a b4 37 e4 a6 e5 fa 99 08 3f 67"
            "e0 67 96 e5 7e 66 fa 9a f4 73 7a 80 9f 93 c2 cf 4c 77 fc fc 23 fd 9c 28 27 7a fc 9c 7b 76 6f e2"
            "7e 66 fb be 7e d6 fe 0d 5d 90 86 5e 85 a1 cd 40 43 53 18 fa 3d 92 a1 db bf 8e a1 df fa 1a ba 1a"
            "bb a1 af 86 6c e8 e5 d0 86 2e f6 18 9a 76 19 fa c2 33 f4 6e 2c 86 b6 7c 0c ed fe 03 5b ce 46 95"
            "0d 7d 2d 67 32 9f cd 37 8a 1a fa 0f b3 64 75 3b"
        ),
    ),
    "v100o": (
        {
            "gr_deferred": 0x080e0b00,
            "gr_mount": 0x080e0b18,
        },
        "0beeabe8d2c797438f4379c1c0015fca3fee09a3b5b687edba172847d4cb4914",
        bytes.fromhex(
            "78 f9 b8 d1 70 68 83 e4 0d 1f 70 9f d9 07 47 9f 79 e9 41 48 9f d9 71 01 f1 7d e6 c2 b0 d1 3e f3"
            "40 f6 99 13 fd 58 38 d8 e7 33 73 dc 9f 8a da 67 0e ae 46 f4 99 5f 23 f5 99 7d e0 7d 66 1f a4 3e"
            "33 03 4d fa cc 53 47 fb cc f0 3e b3 a9 0b 23 47 ae eb 68 9f 79 b4 cf 3c da 67 a6 55 9f f9 c6 7b"
            "6a f6 99 35 46 fb cc a3 7d e6 d1 3e f3 30 ee 33 37 9e a7 a4 cf 0c 6b 61 39 42 5b 58 b0 3e b3 0f"
            "bc cf cc 00 ee 33 33 90 d8 67 66 20 ba cf ec 03 ee 33 33 e0 ed 33 eb af 42 f4 99 1d a7 8e f6 99"
            "47 fb cc a3 7d 66 62 fb cc 00 01 f2 6e 7f"
        ),
    ),
}
