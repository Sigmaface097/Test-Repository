; =========================================================================
;  VANTA — "Null Vector"
;  СОСТОЯНИЯ персонажа. Всё своё: common1.cns не используется, поэтому
;  папку можно кидать в любой Ikemen GO без зависимостей от data/.
;  Порядок: служебные -> стойка -> атаки -> блок -> получение ударов ->
;  KO/победа/появление.
; =========================================================================

[Statedef -3]
; Служебный слой: головокружения у VANTA нет, зато здесь живёт панель
; MOVELIST. Команда a+b+c поднимает её над боем на 5 секунд (300 тиков).

[State -3, Movelist Arm]
type = VarSet
triggerall = AILevel = 0
trigger1 = command = "movelist"
trigger1 = var(10) = 0
v = 10
value = 300

[State -3, Movelist Panel]
type = Explod
trigger1 = var(10) = 300
anim = 9100
id = 9100
pos = 0, 20
postype = back
sprpriority = 20
ontop = 1
bindtime = -1
ownpal = 0

[State -3, Movelist Countdown]
type = VarAdd
trigger1 = var(10) > 0
v = 10
value = -1

[State -3, Movelist Hide]
type = RemoveExplod
trigger1 = var(10) = 1
id = 9100

[Statedef -2]
; Автоблок: если игрок держит назад и враг в зоне удара.
[State -2, Guard stand]
type = ChangeState
triggerall = statetype != A
triggerall = command = "holdback"
triggerall = inguarddist
trigger1 = stateno = 0
trigger2 = stateno = 20
value = 5100

[State -2, Guard crouch]
type = ChangeState
triggerall = statetype = C
triggerall = command = "holdback"
triggerall = inguarddist
trigger1 = stateno = 11
value = 5120

; --- Держим VANTA внутри арены -------------------------------------------
; ScreenBound не даёт выйти за край экрана: игрок упирается в невидимую
; стену, камера за ним не едет. Работает в любой стадии, не только в Null Zone.
[State -2, Stay inside the screen]
type = ScreenBound
trigger1 = 1
value = 1
movecamera = 0

; Пол: если физика или чужой приём загнали VANTA ниже уровня пола (pos y > 0),
; возвращаем его ровно на пол и гасим падение.
[State -2, Floor clamp]
type = PosSet
trigger1 = pos y > 0
y = 0

[State -2, Floor stop]
type = VelSet
trigger1 = pos y >= 0
trigger1 = vel y > 0
y = 0

; Потолок: выше 150 пикселей над полом не пускаем — экран не уезжает.
[State -2, Ceiling clamp]
type = PosSet
trigger1 = pos y < -150
y = -150

[State -2, Ceiling stop]
type = VelSet
trigger1 = pos y <= -150
trigger1 = vel y < 0
y = 0

; ------------------------------- СТОЙКА ----------------------------------
[Statedef 0]
type = S
movetype = I
physics = S
sprpriority = 0
ctrl = 1
anim = 0
velset = 1

[State 0, Walk]
type = ChangeState
trigger1 = command = "holdfwd"
trigger2 = command = "holdback"
value = 20

[State 0, Crouch]
type = ChangeState
trigger1 = command = "holddown"
value = 11

[State 0, Jump]
type = ChangeState
trigger1 = command = "holdup"
value = 40

; ------------------------------ ПРИСЕД ------------------------------------
[Statedef 11]
type = C
movetype = I
physics = C
sprpriority = 0
ctrl = 1
anim = 11
velset = 1

[State 11, Stand]
type = ChangeState
trigger1 = !command = "holddown"
value = 0

; ------------------------------- ХОДЬБА ----------------------------------
[Statedef 20]
type = S
movetype = I
physics = S
sprpriority = 0
ctrl = 1
anim = 20

[State 20, Front]
type = VelSet
trigger1 = command = "holdfwd"
x = const(velocity.walk.fwd.x)

[State 20, Back]
type = VelSet
trigger1 = command = "holdback"
x = const(velocity.walk.back.x)

[State 20, Stop]
type = VelSet
trigger1 = !command = "holdfwd" && !command = "holdback"
x = 0

[State 20, Stand]
type = ChangeState
trigger1 = !command = "holdfwd" && !command = "holdback"
value = 0

[State 20, Crouch]
type = ChangeState
trigger1 = command = "holddown"
value = 11

[State 20, Jump]
type = ChangeState
trigger1 = command = "holdup"
value = 40

; ------------------------------- ПРЫЖОК ----------------------------------
[Statedef 40]
type = S
movetype = I
physics = S
sprpriority = 0
ctrl = 0
anim = 40
velset = 0

[State 40, Up]
type = ChangeState
trigger1 = AnimTime = 0
value = 41

[Statedef 41]
type = A
movetype = I
physics = A
sprpriority = 0
ctrl = 0
anim = 41

[State 41, Velocity]
type = VelSet
trigger1 = time = 0
x = ifelse(command = "holdfwd", const(velocity.jump.fwd.x), ifelse(command = "holdback", const(velocity.jump.back.x), 0))
y = -8.2

[State 41, Fall]
type = ChangeState
trigger1 = Vel Y > 0
value = 42

[Statedef 42]
type = A
movetype = I
physics = A
sprpriority = 0
ctrl = 0
anim = 42

[State 42, Land]
type = ChangeState
trigger1 = Pos Y >= 0 && Vel Y > 0
value = 43

[Statedef 43]
type = S
movetype = I
physics = S
sprpriority = 0
ctrl = 0
anim = 43
velset = 1

[State 43, Done]
type = ChangeState
trigger1 = AnimTime = 0
value = 0

; -------------------------- ЛЁГКИЙ УДАР РУКОЙ ----------------------------
[Statedef 200]
type = S
movetype = A
physics = S
juggle = 4
sprpriority = 2
ctrl = 0
anim = 200
velset = 0

[State 200, Whoosh]
type = PlaySnd
trigger1 = AnimElem = 2, 0
value = S0,0

[State 200, Hit]
type = HitDef
trigger1 = AnimElem = 3, 0
attr = S, NA
damage = 52, 4
guardflag = MA
hitflag = MAF
pausetime = 8, 8
sparkno = 0
guard.sparkno = 0
sparkxy = -8, -66
hitsound = S1,0
guardsound = S2,0
ground.type = High
ground.slidetime = 8
ground.hittime = 12
ground.velocity = -3.2
air.velocity = -2.4, -5
airguard.velocity = -2, -1
yaccel = 0.44

[State 200, Ring]
type = Explod
trigger1 = MoveHit
anim = 7000
postype = p2
pos = 0, -50
ownpal = 1
sprpriority = 4
removetime = -2
scale = 0.55, 0.55

[State 200, End]
type = ChangeState
trigger1 = AnimTime = 0
value = 0
ctrl = 1

; -------------------------- ТЯЖЁЛЫЙ УДАР РУКОЙ ---------------------------
[Statedef 210]
type = S
movetype = A
physics = S
juggle = 6
sprpriority = 2
ctrl = 0
anim = 210
velset = 0

[State 210, Whoosh]
type = PlaySnd
trigger1 = AnimElem = 2, 0
value = S0,1

[State 210, Hit]
type = HitDef
trigger1 = AnimElem = 3, 0
attr = S, NA
damage = 88, 6
guardflag = MA
hitflag = MAF
pausetime = 11, 11
sparkno = 0
guard.sparkno = 0
sparkxy = -10, -70
hitsound = S1,1
guardsound = S2,0
ground.type = High
ground.slidetime = 10
ground.hittime = 16
ground.velocity = -4.4
air.velocity = -3.4, -6.5
airguard.velocity = -2.4, -1.4
yaccel = 0.44

[State 210, Ring]
type = Explod
trigger1 = MoveHit
anim = 7000
postype = p2
pos = 0, -56
ownpal = 1
sprpriority = 4
removetime = -2
scale = 0.75, 0.75

[State 210, End]
type = ChangeState
trigger1 = AnimTime = 0
value = 0
ctrl = 1

; -------------------------- ЛЁГКИЙ УДАР НОГОЙ ----------------------------
[Statedef 220]
type = S
movetype = A
physics = S
juggle = 5
sprpriority = 2
ctrl = 0
anim = 220
velset = 0

[State 220, Whoosh]
type = PlaySnd
trigger1 = AnimElem = 2, 0
value = S0,0

[State 220, Hit]
type = HitDef
trigger1 = AnimElem = 3, 0
attr = S, NA
damage = 60, 5
guardflag = MA
hitflag = MAF
pausetime = 9, 9
sparkno = 0
guard.sparkno = 0
sparkxy = -6, -40
hitsound = S1,0
guardsound = S2,0
ground.type = Low
ground.slidetime = 9
ground.hittime = 13
ground.velocity = -3.4
air.velocity = -2.6, -5.4
airguard.velocity = -2, -1
yaccel = 0.44

[State 220, Ring]
type = Explod
trigger1 = MoveHit
anim = 7000
postype = p2
pos = 0, -40
ownpal = 1
sprpriority = 4
removetime = -2
scale = 0.6, 0.6

[State 220, End]
type = ChangeState
trigger1 = AnimTime = 0
value = 0
ctrl = 1

; -------------------------- ТЯЖЁЛЫЙ УДАР НОГОЙ ---------------------------
[Statedef 230]
type = S
movetype = A
physics = S
juggle = 7
sprpriority = 2
ctrl = 0
anim = 230
velset = 0

[State 230, Whoosh]
type = PlaySnd
trigger1 = AnimElem = 2, 0
value = S0,1

[State 230, Hit]
type = HitDef
trigger1 = AnimElem = 3, 0
attr = S, NA
damage = 96, 7
guardflag = MA
hitflag = MAF
pausetime = 12, 12
sparkno = 0
guard.sparkno = 0
sparkxy = -12, -46
hitsound = S1,1
guardsound = S2,0
ground.type = High
ground.slidetime = 12
ground.hittime = 18
ground.velocity = -4.8
air.velocity = -3.8, -6.2
airguard.velocity = -2.6, -1.6
yaccel = 0.44

[State 230, Ring]
type = Explod
trigger1 = MoveHit
anim = 7000
postype = p2
pos = 0, -46
ownpal = 1
sprpriority = 4
removetime = -2
scale = 0.8, 0.8

[State 230, End]
type = ChangeState
trigger1 = AnimTime = 0
value = 0
ctrl = 1

; --------------------- СПЕЦПРИЁМ: КОПЬЁ ПУСТОТЫ -------------------------
[Statedef 1000]
type = S
movetype = A
physics = S
juggle = 8
sprpriority = 2
ctrl = 0
anim = 1000
velset = 0

[State 1000, Charge]
type = PlaySnd
trigger1 = AnimElem = 2, 0
value = S0,2

[State 1000, Muzzle]
type = Explod
trigger1 = AnimElem = 4, 0
anim = 7000
postype = p1
pos = 40, -58
ownpal = 1
sprpriority = 4
removetime = -2
scale = 0.7, 0.7

[State 1000, Fire sound]
type = PlaySnd
trigger1 = AnimElem = 4, 0
value = S0,6

[State 1000, Lance]
type = Projectile
trigger1 = AnimElem = 4, 0
projanim = 7100
projhitanim = 7101
projremanim = 7101
projremovetime = 140
velocity = 6.5, 0
attr = S, SP
damage = 92, 8
guardflag = MA
hitflag = MAF
pausetime = 10, 10
sparkno = 0
guard.sparkno = 0
sparkxy = 0, -50
hitsound = S1,0
guardsound = S2,0
animtype = Hard
ground.type = High
ground.slidetime = 10
ground.hittime = 14
ground.velocity = -4
air.velocity = -3.4, -4.5
airguard.velocity = -2.4, -1.4
projshadow = -1
ownpal = 1

[State 1000, End]
type = ChangeState
trigger1 = AnimTime = 0
value = 0
ctrl = 1

; ------------------------ СУПЕР: ОБНУЛЕНИЕ ПОЛЯ -------------------------
[Statedef 1100]
type = S
movetype = A
physics = S
juggle = 12
sprpriority = 3
ctrl = 0
anim = 1100
velset = 0
poweradd = -1000

[State 1100, Pause]
type = SuperPause
trigger1 = time = 0
time = 45
anim = -1
sound = S0,3
darken = 1
p2defmul = 1
poweradd = 0

[State 1100, Aura]
type = Explod
trigger1 = time = 0
anim = 7200
postype = p1
pos = 0, -55
ownpal = 1
sprpriority = -1
removetime = -2
scale = 1.2, 1.2

[State 1100, Afterimage]
type = AfterImage
trigger1 = time = 0
time = 60
length = 16
timegap = 1
framegap = 3
trans = add
paladd = 0, 40, 40
palmul = 0.7, 0.95, 0.95
palpostbright = 0, 0, 0

[State 1100, Hit]
type = HitDef
trigger1 = AnimElem = 5, 0
attr = S, HA
damage = 175, 12
guardflag = MA
hitflag = MAF
pausetime = 13, 15
sparkno = 0
guard.sparkno = 0
sparkxy = -20, -66
hitsound = S1,1
guardsound = S2,0
ground.type = High
ground.slidetime = 16
ground.hittime = 22
ground.velocity = -5, -4
air.velocity = -4, -7.5
airguard.velocity = -3, -2
yaccel = 0.44

[State 1100, Ring]
type = Explod
trigger1 = MoveHit
anim = 7000
postype = p2
pos = 0, -60
ownpal = 1
sprpriority = 5
removetime = -2
scale = 1.0, 1.0

[State 1100, End]
type = ChangeState
trigger1 = AnimTime = 0
value = 0
ctrl = 1

; -------------------------------- БЛОК -----------------------------------
[Statedef 5100]
type = S
movetype = I
physics = S
sprpriority = 0
ctrl = 0
anim = 150
velset = 1

[State 5100, Hold]
type = ChangeState
trigger1 = AnimTime = 0
value = 5110

[Statedef 5110]
type = S
movetype = I
physics = S
sprpriority = 0
ctrl = 0
anim = 150
velset = 1

[State 5110, Release]
type = ChangeState
trigger1 = !command = "holdback"
value = 0

[State 5110, Crouch]
type = ChangeState
trigger1 = command = "holddown"
value = 5120

[Statedef 5120]
type = C
movetype = I
physics = C
sprpriority = 0
ctrl = 0
anim = 152
velset = 1

[State 5120, Release]
type = ChangeState
trigger1 = !command = "holdback" && !command = "holddown"
value = 0

; --------------------------- БЛОК СОРВАЛ УДАР ----------------------------
[Statedef 1500]
type = S
movetype = H
physics = S
sprpriority = 0
ctrl = 0
anim = 1500

[State 1500, Release]
type = ChangeState
trigger1 = !command = "holdback"
value = 0

[State 1500, Back to guard]
type = ChangeState
trigger1 = AnimTime = 0
value = 5110

[Statedef 1510]
type = C
movetype = H
physics = C
sprpriority = 0
ctrl = 0
anim = 1510

[State 1510, Release]
type = ChangeState
trigger1 = !command = "holdback" && !command = "holddown"
value = 0

[State 1510, Back to guard]
type = ChangeState
trigger1 = AnimTime = 0
value = 5120

; --------------------------- ПОЛУЧЕНИЕ УДАРОВ ----------------------------
[Statedef 5000]
type = S
movetype = H
physics = S
sprpriority = 0
ctrl = 0
anim = 5000

[State 5000, End]
type = ChangeState
trigger1 = AnimTime = 0
value = 0
ctrl = 1

[Statedef 5010]
type = C
movetype = H
physics = C
sprpriority = 0
ctrl = 0
anim = 5010

[State 5010, End]
type = ChangeState
trigger1 = AnimTime = 0
value = 0
ctrl = 1

[Statedef 5020]
type = A
movetype = H
physics = A
sprpriority = 0
ctrl = 0
anim = 5020

[State 5020, Fall]
type = ChangeState
trigger1 = Vel Y > 0
value = 5030

[Statedef 5030]
type = A
movetype = H
physics = A
sprpriority = 0
ctrl = 0
anim = 5030

[State 5030, Land]
type = ChangeState
trigger1 = Pos Y >= 0 && Vel Y > 0
value = 5035

[Statedef 5035]
type = S
movetype = H
physics = S
sprpriority = 0
ctrl = 0
anim = 5035
velset = 1

[State 5035, End]
type = ChangeState
trigger1 = AnimTime = 0
value = 0
ctrl = 1

; --------------------------------- KO ------------------------------------
[Statedef 5900]
type = L
movetype = I
physics = N
sprpriority = 0
ctrl = 0
anim = 5900

[State 5900, Boom]
type = PlaySnd
trigger1 = time = 0
value = S0,4

; ------------------------------- ПОБЕДА ----------------------------------
[Statedef 180]
type = S
movetype = I
physics = S
sprpriority = 0
ctrl = 0
anim = 120
velset = 1

; ----------------------------- ПОЯВЛЕНИЕ ---------------------------------
[Statedef 190]
type = S
movetype = I
physics = S
sprpriority = 0
ctrl = 0
anim = 190
velset = 1

[State 190, Sound]
type = PlaySnd
trigger1 = time = 0
value = S0,5

[State 190, Done]
type = ChangeState
trigger1 = AnimTime = 0
value = 0

; ============================ ИИ (WATCH/CPU) ==============================
; Эти состояния вызывает только [Statedef -1] из vanta.cmd при AILevel > 0.
; Живой игрок в них не попадает.

[Statedef 1050]
; Сближение: идём к противнику, пока дистанция больше удара.
type = S
movetype = I
physics = S
sprpriority = 0
ctrl = 1
anim = 20

[State 1050, Face Enemy]
type = Turn
trigger1 = p2bodydist X < -4

[State 1050, Advance]
type = VelSet
trigger1 = 1
x = ifelse(p2bodydist X > 0, 2.7, -2.7)

[Statedef 1051]
; Короткий шаг назад — используется, если противник вплотную.
type = S
movetype = I
physics = S
sprpriority = 0
ctrl = 1
anim = 20
velset = 1

[State 1051, Backstep]
type = VelSet
trigger1 = 1
x = -2.1

[State 1051, End]
type = ChangeState
trigger1 = time > 14
value = 0
