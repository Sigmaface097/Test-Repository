import sys, os
sys.path.insert(0, "/tmp/g2")
from hero_head import hero, W, H, new
from PIL import Image

OUT = "/tmp/g2/mod/data/chars/volt"
os.makedirs(OUT, exist_ok=True)

BASE = dict(head=(64,40), hip=(64,90), sh_l=(54,72), sh_r=(74,72),
            el_l=(46,84), el_r=(82,84), hd_l=(44,96), hd_r=(84,96),
            kn_l=(58,104), kn_r=(70,104), ft_l=(56,118), ft_r=(72,118),
            lean=0, crest=1.0, scarf=[(72,64),(90,58),(102,64)])
def P(**kw):
    d = dict(BASE); d.update(kw); return d

POSES = {
 "idle1": P(),
 "idle2": P(head=(64,41), el_l=(46,85), hd_l=(43,97)),
 "idle3": P(head=(64,39), ft_r=(73,117), el_r=(83,83)),
 "run1": P(head=(66,42), kn_l=(50,102), kn_r=(78,102), ft_l=(40,114), ft_r=(90,112),
           el_l=(44,76), hd_l=(32,68), el_r=(86,86), hd_r=(96,90), lean=2,
           scarf=[(74,62),(96,52),(116,58)]),
 "run2": P(head=(66,40), kn_l=(58,100), kn_r=(70,106), ft_l=(50,110), ft_r=(80,118),
           el_l=(48,80), hd_l=(38,72), el_r=(84,84), hd_r=(94,88), lean=2,
           scarf=[(74,62),(94,56),(112,50)]),
 "run3": P(head=(66,42), kn_l=(76,102), kn_r=(54,102), ft_l=(92,112), ft_r=(38,114),
           el_l=(48,86), hd_l=(36,90), el_r=(84,76), hd_r=(96,68), lean=2,
           scarf=[(74,62),(96,64),(116,58)]),
 "run4": P(head=(66,40), kn_l=(62,104), kn_r=(68,100), ft_l=(58,118), ft_r=(78,112),
           el_l=(48,84), hd_l=(38,88), el_r=(84,78), hd_r=(94,72), lean=2,
           scarf=[(74,62),(92,60),(110,64)]),
 "jump": P(head=(62,34), hip=(62,82), kn_l=(48,94), kn_r=(74,92), ft_l=(42,104), ft_r=(82,102),
           el_l=(48,60), hd_l=(42,48), el_r=(80,58), hd_r=(86,46), scarf=[(72,60),(88,48),(104,52)]),
 "jumpatk": P(head=(58,32), hip=(60,80), kn_l=(46,90), kn_r=(78,92), ft_l=(36,98), ft_r=(88,104),
              el_l=(50,56), hd_l=(44,44), el_r=(86,54), hd_r=(96,44), scarf=[(70,58),(86,44),(102,46)]),
 "atk1a": P(head=(60,40), el_r=(76,74), hd_r=(66,84), lean=-1),
 "atk1b": P(head=(66,40), sh_r=(76,70), el_r=(90,70), hd_r=(108,66), el_l=(44,80), hd_l=(34,90), lean=2,
            scarf=[(76,62),(98,56),(118,60)]),
 "atk2a": P(head=(62,40), kn_r=(66,100), ft_r=(70,114), lean=-1),
 "atk2b": P(head=(58,40), sh_r=(74,72), el_r=(88,74), hd_r=(104,68), kn_r=(92,88), ft_r=(108,82),
            el_l=(44,82), hd_l=(34,92), scarf=[(72,60),(90,54),(106,58)]),
 "dash1": P(head=(56,46), hip=(58,92), kn_l=(44,106), kn_r=(64,106), ft_l=(34,116), ft_r=(72,118),
            el_l=(42,78), hd_l=(32,72), el_r=(68,86), hd_r=(80,94), lean=3,
            scarf=[(70,62),(92,54),(112,52)]),
 "dash2": P(head=(54,48), hip=(56,94), kn_l=(40,108), kn_r=(60,108), ft_l=(30,118), ft_r=(68,120),
            el_l=(38,82), hd_l=(28,76), el_r=(64,90), hd_r=(76,98), lean=4,
            scarf=[(68,62),(90,50),(110,46)]),
 "hurt": P(head=(58,38), el_l=(44,64), hd_l=(36,56), el_r=(86,64), hd_r=(94,56)),
 "fall1": P(head=(56,42), hip=(62,88), kn_l=(48,98), kn_r=(76,96), ft_l=(40,108), ft_r=(84,104),
            el_l=(42,70), hd_l=(32,62), el_r=(86,68), hd_r=(96,60)),
 "fall2": P(head=(54,60), hip=(62,96), kn_l=(42,102), kn_r=(80,100), ft_l=(32,108), ft_r=(90,106),
            el_l=(38,86), hd_l=(26,82), el_r=(90,84), hd_r=(100,78)),
 "rise1": P(head=(60,52), hip=(64,96), kn_l=(54,108), kn_r=(74,106), ft_l=(50,120), ft_r=(78,118),
            el_l=(52,86), hd_l=(48,98), el_r=(78,86), hd_r=(82,98)),
 "rise2": P(head=(63,43), el_l=(48,87), el_r=(80,87)),
 "death1": P(head=(56,46), el_l=(42,62), hd_l=(32,52), el_r=(86,62), hd_r=(96,52)),
 "death2": P(head=(54,66), hip=(62,98), kn_l=(44,104), kn_r=(80,102), ft_l=(34,110), ft_r=(90,108),
             el_l=(36,88), hd_l=(24,80), el_r=(92,86), hd_r=(102,78)),
 "death3": P(head=(52,82), hip=(60,104), kn_l=(42,108), kn_r=(78,106), ft_l=(32,114), ft_r=(88,112),
             el_l=(34,96), hd_l=(22,90), el_r=(94,94), hd_r=(104,88)),
 "victory": P(head=(66,36), el_r=(80,50), hd_r=(84,26), el_l=(48,84), hd_l=(40,96)),
}
for name, pose in POSES.items():
    hero(pose).resize((W,H), Image.LANCZOS).save(f"{OUT}/{name}.png")

sheet = Image.new("RGBA", (W*8, H*3), (36,40,52,255))
for i, n in enumerate(list(POSES)[:24]):
    sheet.alpha_composite(Image.open(f"{OUT}/{n}.png"), ((i%8)*W, (i//8)*H))
sheet.convert("RGB").save("/tmp/g2/hero_final.png")
print("hero frames:", len(POSES))
