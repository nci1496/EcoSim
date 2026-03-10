import numpy as np
import matplotlib.pyplot as plt
import matplotlib.animation as animation
import random

DEBUG=True

MAP_SIZE = 50
NUM_AGENTS = 20

DAY_LENGTH = 50
NIGHT_LENGTH = 20

# 地图类型
EMPTY = 0
WATER = 1
BERRY = 2
CAVE = 3

#资源数量
NUM_WATER = 10
NUM_BERRY = 10
NUM_CAVE=3

class Agent:
    def __init__(self, world):
        self.world = world
        self.x = random.randint(0, MAP_SIZE-1)
        self.y = random.randint(0, MAP_SIZE-1)
        self.hunger = 0
        self.thirst = 0
        self.energy = 100
        self.alive = True
        self.in_cave = False
        self.max_energy =100

    def calculateEnergy(self,num):
        temp=self.energy+num
        if temp<0:
            temp=0
        elif temp>self.max_energy:
            temp=self.max_energy
        self.energy=temp
        return self.energy


    def move_towards(self, target):
        if target is None:
            return
        tx, ty = target
        if self.x < tx: self.x += 1
        elif self.x > tx: self.x -= 1
        if self.y < ty: self.y += 1
        elif self.y > ty: self.y -= 1

    def random_move(self):
        self.x = max(0, min(MAP_SIZE-1, self.x + random.choice([-1,0,1])))
        self.y = max(0, min(MAP_SIZE-1, self.y + random.choice([-1,0,1])))

    def find_nearest(self, positions):
        if not positions:
            return None
        min_dist = float('inf')
        nearest = None
        for (x, y) in positions:
            dist = abs(self.x - x) + abs(self.y - y)
            if dist < min_dist:
                min_dist = dist
                nearest = (x, y)
        return nearest

    def update(self):
        if not self.alive:
            return

        self.hunger += 1
        self.thirst += 1

        if self.world.is_day:
            if self.thirst > 20:
                target = self.find_nearest([w["pos"] for w in self.world.water_sources])
                #防止target为空
                if target:
                    self.move_towards(target)
                else:
                    self.random_move()

                for w in self.world.water_sources:
                    if w["pos"] == (self.x, self.y):
                        if w["current"] < w["capacity"]:
                            self.thirst = 0
                            w["current"] += 1
                        break
            elif self.hunger > 20:
                target = self.find_nearest(
                    [b["pos"] for b in self.world.berry_sources if b["has_berry"]]
                )
                if target:
                    self.move_towards(target)
                else:
                    self.random_move()
                for b in self.world.berry_sources:
                    if b["pos"] == (self.x, self.y) and b["has_berry"]:
                        self.hunger = 0
                        b["has_berry"] = False
                        break
            else:
                self.random_move()
        else:
            target = self.find_nearest([c["pos"] for c in self.world.cave_sources])
            self.move_towards(target)

            for c in self.world.cave_sources:
                if c["pos"] == (self.x, self.y):
                    if c["current"] < c["capacity"]:
                        c["current"] += 1
                        self.in_cave = True
                    else:
                        self.in_cave = False
                    break

        #回复能量
        if self.hunger <30 and self.thirst <30:
            if self.in_cave and (not self.world.is_day):
                self.energy=self.calculateEnergy(5)
            else:
                self.energy=self.calculateEnergy(2)




        if self.hunger > 50 or self.thirst > 50:
            self.energy =self.calculateEnergy(-1)
        if not self.world.is_day:
            if not self.in_cave:
                self.energy =self.calculateEnergy(-2)
        if self.energy <= 0:
            self.alive = False

class World:
    def __init__(self):
        self.map = np.zeros((MAP_SIZE, MAP_SIZE))

        ## 资源
        # 水源
        self.water_sources=[]
        for _ in range(NUM_WATER):
            x = random.randint(0, MAP_SIZE-1)
            y = random.randint(0, MAP_SIZE-1)
            self.water_sources.append({
                "pos":(x,y),
                "capacity":2,
                "current":0
            })
            self.map[x,y] = WATER

        # 浆果
        self.berry_sources=[]

        for _ in range(NUM_BERRY):
            x = random.randint(0, MAP_SIZE - 1)
            y = random.randint(0, MAP_SIZE - 1)
            self.berry_sources.append({
                "pos": (x, y),
                "has_berry": True,
                "regen_timer": 0,
                "regen_time": 30
            })
            self.map[x, y] = BERRY

        # 洞穴
        self.cave_sources=[]
        self.cave_positions = [(45,35),(10,10),(25,25)]

        for pos in self.cave_positions:
            self.cave_sources.append({
                "pos": pos,
                "capacity": 5,
                "current": 0
            })
            self.map[pos] = CAVE

        self.agents = [Agent(self) for _ in range(NUM_AGENTS)]
        self.time = 0
        self.is_day = True

    def debug_info(self):
        alive = sum(1 for a in self.agents if a.alive)
        avg_hunger = np.mean([a.hunger for a in self.agents if a.alive])
        avg_thirst = np.mean([a.thirst for a in self.agents if a.alive])
        avg_energy=np.mean([a.energy for a in self.agents if a.alive])
        print(f"Time: {self.time} | Alive: {alive} | Avg Hunger: {avg_hunger:.1f} | Avg Thirst: {avg_thirst:.1f} | Avg Energy: {avg_thirst:.1f}")
    def update(self):
        #时间更新
        self.time += 1

        cycle = DAY_LENGTH + NIGHT_LENGTH
        phase = self.time % cycle

        if phase < DAY_LENGTH:
            self.is_day = True
        else:
            self.is_day = False

        #资源更新（当前值清零）
        for w in self.water_sources:
            w["current"]=0
        for b in self.berry_sources:
            if not b["has_berry"]:
                b["regen_timer"] += 1
                if b["regen_timer"] >= b["regen_time"]:
                    b["has_berry"] = True
                    b["regen_timer"] = 0
        for c in self.cave_sources:
            c["current"] = 0

        #个体更新
        for agent in self.agents:
            agent.update()
        if DEBUG and self.time%20==0:
            self.debug_info()

world = World()

fig, ax = plt.subplots()

def animate(frame):
    ax.clear()
    world.update()
    #地图底色
    ax.imshow(world.map.T, origin='lower', cmap='terrain')
    #水源
    for w in world.water_sources:
        x, y = w["pos"]
        ax.scatter(x, y, c="blue", s=80)
    #浆果
    for b in world.berry_sources:
        x, y = b["pos"]
        if b["has_berry"]:
            ax.scatter(x, y, c='green', s=80, marker='o')
        else:
            ax.scatter(x, y, c='gray', s=80, marker='o')
    #个体绘制
    alive_agents = [a for a in world.agents if a.alive]

    xs = [a.x for a in alive_agents]
    ys = [a.y for a in alive_agents]

    colors = []

    for a in alive_agents:
        brightness = max(0, min(1, a.energy / 100))
        colors.append((brightness, brightness, brightness))

    ax.scatter(xs, ys, c=colors, s=40)

    #时间信息
    TimeInDay=world.time%(DAY_LENGTH+NIGHT_LENGTH)
    WorldDate=(world.time-TimeInDay)/(DAY_LENGTH+NIGHT_LENGTH)+1
    ax.set_title(f"Time: {TimeInDay} | " + ("Day" if world.is_day else "Night")+f"{WorldDate}")


ani = animation.FuncAnimation(fig, animate, frames=500, interval=100)
plt.show()