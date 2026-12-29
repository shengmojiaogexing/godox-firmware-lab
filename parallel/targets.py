"""The only targets allowed to use the optional firmware engine."""
REVISION = "ad254319b44688eca3c3a50b175c4d3f76c254b6"
TARGETS = (
    "it30proc", "it30pron", "it30pros", "it30prof", "it30proo", "it30prol",
    "x3pro", "x3pron", "x3pros", "x3prof", "x3proo",
    "v100c", "v100n", "v100s", "v100f", "v100o",
    "ad200_v1", "ad200proii_mask",
    "v860iiic", "v860iiin", "v860iiis", "v860iiif", "v860iiio",
)
# AD200 Pro and Version A are exclusively served by OpenFlash, even in mixed batches.
OPENFLASH_ONLY = ("ad200", "ad200a")
