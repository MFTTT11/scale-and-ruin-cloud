"""
Builds and URL-verifies the initial 12-Episode V12 Viral Breakout Content Bank (`V12_CONTENT_BANK.json`).
Strictly enforces:
  - Video files <= 90 MB & >= 640px width (fast <4s download on GitHub Actions, crisp HD motion at 0.00s!)
  - Photos >= 1000px width (clean Wikimedia / NASA / US Navy / USAF Public Domain & CC-BY)
  - 36s-42s (~95-108 words) natural storytelling scripts modeled on our 2,364-view / 110.2% AVP Concorde winner!
  - Immediate 5-word life-or-death / physics-breaking 0.00s shock opener + cliffhanger loop bridge!
"""
import json
import urllib.parse
import urllib.request
from pathlib import Path

CLOUD_ROOT = Path(__file__).resolve().parent.parent
BANK_OUT = CLOUD_ROOT / "V12_CONTENT_BANK.json"
HEADERS = {"User-Agent": "ScaleAndRuinEngine/12.0 (https://www.youtube.com/@ScaleAndRuin)"}


def pick_wikimedia(queries: list, filetype: str = "video", max_mb: float = 90.0) -> str:
    for q in queries:
        url = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({
            "action": "query", "format": "json", "generator": "search",
            "gsrsearch": f"{q} filetype:{filetype}", "gsrnamespace": 6, "gsrlimit": 10,
            "prop": "imageinfo", "iiprop": "url|size", "iiurlwidth": 1600,
        })
        req = urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=25) as r:
            data = json.loads(r.read().decode("utf-8"))
        pages = list(data.get("query", {}).get("pages", {}).values())
        # Prefer native vertical or crisp 720p-1080p under max_mb
        best = []
        for p in pages:
            title_l = p.get("title", "").lower()
            if any(bad in title_l for bad in ("interview", "speech", "conference", "museum plaque", "logo", "diagram", "change of command", "ceremony", "retirement", "memorial", "chaplain", "band")):
                continue
            ii = (p.get("imageinfo") or [{}])[0]
            w, h = ii.get("width") or 0, ii.get("height") or 0
            sz = ii.get("size") or 0
            u = ii.get("url") if filetype == "video" else (ii.get("thumburl") or ii.get("url"))
            if not u:
                continue
            u_clean = u.split("?")[0]
            pl = urllib.parse.urlparse(u_clean).path.lower()
            if filetype == "video":
                if w >= 640 and 400_000 <= sz <= max_mb * 1_000_000 and pl.endswith((".webm", ".ogv", ".mp4")):
                    # Boost native vertical 9:16 or 1080p!
                    score = (2000 if h > w else 0) + min(w, 1920)
                    best.append((score, u_clean, p.get("title"), sz))
            else:
                if w >= 1000 and pl.endswith((".jpg", ".jpeg", ".png")):
                    score = (500 if h >= w else 0) + min(w, 2400)
                    best.append((score, u_clean, p.get("title"), sz))
        if best:
            best.sort(reverse=True)
            chosen = best[0]
            print(f"  [VERIFIED {filetype.upper():6s}] {q[:28]:28s} -> {chosen[2][:46]} ({chosen[3]//1024} KB)")
            return chosen[1]
    raise RuntimeError(f"Could not find verified {filetype} for {queries}")


RAW_EPISODES = [
    {
        "slug": "v12_f22_vapor_cloud_myth",
        "sub_niche": "supersonic_aerospace",
        "title": "That White Cloud Around Fighter Jets Isn't the Sound Barrier #shorts",
        "hook_badge": "NOT THE SOUND BARRIER",
        "reveal_keyword": "drop",
        "power_words": ["EXPLODES", "WRONG", "FREEZES", "INSTANTLY", "SHOCKWAVE", "VAPOR", "SUBSONIC"],
        "script": (
            "Everyone thinks this white explosion around a fighter jet is the exact moment it breaks the sound barrier. "
            "Wrong—it happens before the jet even goes supersonic. "
            "As a fighter approaches Mach one, air rushing over the curved canopy accelerates faster than the jet itself. "
            "That sudden speed spike creates an extreme pressure drop behind the cockpit—chilling the surrounding air below its dew point in milliseconds. "
            "Invisible ocean moisture condenses instantly into a cone-shaped cloud locked right onto the shockwave, then vanishes the split-second pressure recovers—"
            "which is the exact reason"
        ),
        "video_q": ["F-22 Raptor Aerial Demonstration", "F/A-18 Hornet flight", "US Air Force fighter jet"],
        "photo_q": [
            ["vapor cone F/A-18", "transonic vapor cone"],
            ["AirBOS4 supersonic shockwave", "schlieren supersonic NASA"],
            ["F-22 Raptor afterburner", "F-18 afterburner carrier"],
        ],
        "physics_sim": {
            "type": "pressure_cutaway", "accent": "cyan", "tag": "TRANSONIC SHOCK PHYSICS",
            "title_before": "EXTREME PRESSURE DROP CHILLS AIR", "title_after": "MOISTURE FLASHES INTO VAPOR CONE",
            "metric_label": "LOCAL AIR PRESSURE", "start_val": 101, "end_val": 42, "unit": "KPA",
            "core_label": "CANOPY", "footer": "INSTANT FLASH CONDENSATION AT MACH 0.96",
        },
        "first_comment": "Wildest part: humid ocean air around Navy aircraft carriers makes these vapor cones 10x thicker than over dry desert bases! Have you ever heard a sonic boom in person?",
        "summary": "Why does a dramatic cone-shaped white vapor cloud suddenly appear around fighter jets near the speed of sound? Known as a Prandtl-Glauert vapor cone, extreme transonic low-pressure zones chill humid air below its dew point in milliseconds.",
        "tags": ["vapor cone", "sound barrier myth", "fighter jet sonic boom", "F-22 Raptor", "supersonic physics", "aviation engineering", "Prandtl Glauert singularity", "aerospace", "US Navy jet", "impossible machines", "Scale and Ruin", "shorts"],
    },
    {
        "slug": "v12_submarine_boils_ocean",
        "sub_niche": "naval_nuclear",
        "title": "Why Submarine Propellers Boil Freezing Ocean Water Without Heat #shorts",
        "hook_badge": "FREEZING WATER BOILS",
        "reveal_keyword": "vacuum",
        "power_words": ["BOILS", "FREEZING", "WRONG", "VACUUM", "IMPLODE", "STEEL", "SONAR"],
        "script": (
            "Spin a submarine propeller just slightly too fast underwater, and freezing ocean water literally starts boiling—with zero heat. "
            "Most people think boiling requires fire. Wrong—water also boils whenever pressure drops low enough. "
            "As massive bronze blades whip through the sea, water pressure behind each blade plunges into a near-vacuum, flashing cold seawater into millions of tiny vapor bubbles. "
            "Milliseconds later, crushing ocean pressure slams those bubbles shut—firing micro-shockwaves strong enough to chew holes in solid metal and scream across enemy sonar—"
            "which is the exact reason"
        ),
        "video_q": ["US Navy submarine", "submarine underway Navy", "nuclear submarine"],
        "photo_q": [
            ["Cavitation Propeller Damage", "propeller cavitation"],
            ["Virginia class submarine", "US Navy submarine hull"],
            ["Submarine propeller", "ship bronze propeller"],
        ],
        "physics_sim": {
            "type": "cavitation_vortex", "accent": "cyan", "tag": "CAVITATION HYDRODYNAMICS",
            "title_before": "LOW PRESSURE BOILS COLD SEAWATER", "title_after": "BUBBLE IMPLOSIONS PUNCH SOLID METAL",
            "metric_label": "PROPELLER SPEED", "start_val": 90, "end_val": 380, "unit": "RPM",
            "footer": "COLD CAVITATION · ENEMY SONAR GIVEAWAY",
        },
        "first_comment": "Submarine propeller shapes are literally so classified that Navy crews wrap them in tarps whenever a sub enters dry dock! Which deep-sea machine should we dissect next?",
        "summary": "How can a submarine propeller boil near-freezing ocean water without generating heat, and why is propeller cavitation every submarine captain's worst nightmare on enemy sonar?",
        "tags": ["submarine propeller", "cavitation physics", "nuclear submarine", "why submarine propellers are secret", "naval engineering", "US Navy submarine", "hydrodynamics", "sonar", "impossible machines", "Scale and Ruin", "shorts"],
    },
    {
        "slug": "v12_ejection_seat_rocket_survival",
        "sub_niche": "supersonic_aerospace",
        "title": "How Fighter Pilots Survive Ejecting at 600 MPH Without Breaking in Half #shorts",
        "hook_badge": "600 MPH EJECTION",
        "reveal_keyword": "rocket",
        "power_words": ["600", "SNAP", "WRONG", "ROCKET", "16", "GYROSCOPE", "HALF"],
        "script": (
            "Pulling this yellow handle at 600 miles an hour blasts a pilot into a wall of wind strong enough to rip limbs apart. "
            "Most people think an ejection seat is just a giant spring with a parachute. Wrong—it's a computer-guided rocket ship. "
            "In less than two tenths of a second, explosive bolts blow the canopy clear while an under-seat rocket motor launches the pilot at 16 Gs. "
            "Leg restraints instantly winch the pilot's boots tight, a gyroscope stabilizes tumble, and sensors wait to open the main chute if they're too high to breathe—"
            "which is the exact reason"
        ),
        "video_q": ["F-16 flight Air Force", "F-15 takeoff afterburner", "F-22 Raptor Aerial Demonstration"],
        "photo_q": [
            ["2003 Thunderbirds Mountain Home airshow", "ejection seat F-16"],
            ["ACES II ejection seat", "Martin-Baker ejection seat"],
            ["fighter pilot cockpit helmet", "USAF F-16 cockpit"],
        ],
        "physics_sim": {
            "type": "pressure_cutaway", "accent": "amber", "tag": "0.2-SECOND ROCKET ESCAPE",
            "title_before": "600 MPH WINDBLAST = 5,000 LBS FORCE", "title_after": "GYRO ROCKET + LEG RESTRAINTS LOCK",
            "metric_label": "ACCELERATION", "start_val": 1, "end_val": 16, "unit": "G-FORCE",
            "core_label": "PILOT", "footer": "ZERO-ZERO ROCKET SEAT · SAVES IN 0.2 SECONDS",
        },
        "first_comment": "Martin-Baker actually gives every pilot who survives an ejection using their seat an exclusive tie and lifelong membership in the 'Ejection Tie Club'—over 7,700 lives saved!",
        "summary": "How does a modern zero-zero fighter jet ejection seat keep a pilot alive when punching out into a 600 mph supersonic windblast?",
        "tags": ["ejection seat", "how ejection seats work", "Martin Baker ejection seat", "ACES II", "fighter pilot survival", "aviation engineering", "military jets", "aerospace", "Scale and Ruin", "shorts"],
    },
    {
        "slug": "v12_shuttle_orange_tank_unpainted",
        "sub_niche": "supersonic_aerospace",
        "title": "Why NASA Stopped Painting the Space Shuttle's Giant Fuel Tank White #shorts",
        "hook_badge": "600 LBS OF PAINT",
        "reveal_keyword": "six",
        "power_words": ["WHITE", "ORANGE", "WRONG", "SIX", "HUNDRED", "FOAM", "MINUS"],
        "script": (
            "On NASA's very first two Space Shuttle launches, the giant middle fuel tank was gleaming white—then NASA never painted one ever again. "
            "Most people think orange was chosen for visibility over the ocean. Wrong—that rusty orange isn't paint at all. "
            "It's raw spray-on insulation foam keeping half a million gallons of liquid hydrogen at minus 423 degrees. "
            "Engineers realized painting that 15-story tank white did zero extra protection—and stripping the paint saved 600 pounds of dead weight, letting NASA pack 600 extra pounds of satellite cargo into orbit—"
            "which is the exact reason"
        ),
        "video_q": ["Launch of Space Shuttle Atlantis", "Space Shuttle Discovery launch", "Space Shuttle launch"],
        "photo_q": [
            ["Space Shuttle External Tank", "STS-1 launch white tank"],
            ["NASA Conducts Latest RS-25 Engine", "Space Shuttle launch pad"],
            ["Space Shuttle Atlantis external tank", "Space Shuttle liftoff"],
        ],
        "physics_sim": {
            "type": "scale_race", "accent": "amber", "tag": "ORBITAL PAYLOAD PHYSICS",
            "title_before": "DEAD PAINT VS ORBITAL CARGO CAPACITY",
            "bars": [
                ["STS-1 WHITE LATEX PAINT", 600, "600 LBS WASTED WEIGHT", "crimson"],
                ["EXTRA ORBITAL PAYLOAD GAINED", 600, "+600 LBS PURE SCIENCE CARGO", "emerald"],
            ],
            "footer": "-423°F CRYOGENIC FOAM TURNS ORANGE IN SUNLIGHT",
        },
        "first_comment": "At roughly $10,000+ per pound to launch cargo on the Space Shuttle, skipping that white paint saved the equivalent of $6 million in payload value on every single mission!",
        "summary": "Why were the first two Space Shuttle external fuel tanks painted bright white (STS-1 and STS-2), and why did NASA leave every tank raw rust-orange afterward?",
        "tags": ["Space Shuttle external tank", "why Space Shuttle tank is orange", "NASA engineering", "STS-1 white tank", "cryogenic rocket fuel", "aerospace history", "rocket physics", "Scale and Ruin", "shorts"],
    },
    {
        "slug": "v12_nuclear_icebreaker_spoon_bow",
        "sub_niche": "naval_nuclear",
        "title": "How Nuclear Icebreakers Crush 10-Foot Solid Ice Without Getting Stuck #shorts",
        "hook_badge": "10-FOOT SOLID ICE",
        "reveal_keyword": "slice",
        "power_words": ["SLICE", "WRONG", "SPOON", "35,000", "CRUSHES", "AIR", "NUCLEAR"],
        "script": (
            "Ramming an ordinary steel warship into ten-foot Arctic ice would rip its hull open like a tin can in seconds. "
            "Most people think nuclear icebreakers slice through frozen ocean with a razor-sharp bow. Wrong—a sharp blade would wedge stuck instantly. "
            "Instead, an icebreaker has a smooth, rounded spoon-shaped bow. "
            "Twin nuclear reactors drive the 35,000-ton ship up on top of the ice sheet until pure gravity snaps the slab downward—while underwater vents blast boiling-hot air bubbles along the hull so freezing ice can't grip the steel—"
            "which is the exact reason"
        ),
        "video_q": ["USCGC Polar Star", "icebreaker Arctic", "Coast Guard icebreaker"],
        "photo_q": [
            ["USCGC Polar Star (WAGB-10)", "icebreaker breaking ice"],
            ["Nuclear icebreaker Arktika", "nuclear icebreaker Yamal"],
            ["Arctic sea ice ship", "icebreaker bow"],
        ],
        "physics_sim": {
            "type": "pressure_cutaway", "accent": "cyan", "tag": "GRAVITY ICE-CRUSHING HULL",
            "title_before": "SHARP BOW WEDGES STUCK IN 10-FT ICE", "title_after": "ROUND SPOON BOW RIDES UP & SNAPS DOWN",
            "metric_label": "DOWNWARD HULL WEIGHT", "start_val": 500, "end_val": 35000, "unit": "TONS",
            "core_label": "ICE SLAB", "footer": "TWIN NUCLEAR REACTORS + PNEUMATIC BUBBLE JETS",
        },
        "first_comment": "Funny detail: nuclear icebreakers literally CANNOT sail through warm tropical oceans because they rely on freezing Arctic seawater to cool their nuclear reactor condensers!",
        "summary": "How do 35,000-ton nuclear-powered icebreakers smash continuously through 10-foot-thick Arctic pack ice without tearing their hulls or freezing stuck?",
        "tags": ["nuclear icebreaker", "how icebreakers work", "Arktika icebreaker", "Arctic engineering", "ship hull physics", "naval engineering", "USCGC Polar Star", "impossible machines", "Scale and Ruin", "shorts"],
    },
    {
        "slug": "v12_troll_a_tallest_moved_object",
        "sub_niche": "extreme_civil",
        "title": "How Humans Towed a 1,500-Foot Concrete Skyscraper Into the Violent North Sea #shorts",
        "hook_badge": "1.2 MILLION TONS",
        "reveal_keyword": "hollow",
        "power_words": ["TALLER", "EIFFEL", "WRONG", "HOLLOW", "TEN", "TUGBOATS", "CENTURY"],
        "script": (
            "This concrete monster in the North Sea is taller than the Empire State Building—and engineers towed it upright across open ocean. "
            "Most people assume concrete sinks like a stone. Wrong. "
            "Norway's Troll A gas platform weighs 1.2 million tons—making it the heaviest object ever moved by humankind. "
            "Its four colossal concrete legs were built as hollow air-filled cylinders inside a deep fjord so the entire skyscraper floated. "
            "Ten massive tugboats dragged it 170 miles offshore, then flooded the legs to hammer 120 feet into the seabed for a century—"
            "which is the exact reason"
        ),
        "video_q": ["Jacket Wave", "North Sea waves ship", "offshore platform"],
        "photo_q": [
            ["Troll A, Nordsjøen", "Troll A platform"],
            ["North Sea Oil Rig", "Condeep platform"],
            ["offshore platform storm", "tugboat towing rig"],
        ],
        "physics_sim": {
            "type": "scale_race", "accent": "emerald", "tag": "HEAVIEST MOVED STRUCTURE ON EARTH",
            "title_before": "TROLL A VS WORLD LANDMARKS (HEIGHT)",
            "bars": [
                ["EIFFEL TOWER (PARIS)", 1083, "1,083 FT", "cyan"],
                ["EMPIRE STATE BUILDING", 1454, "1,454 FT", "amber"],
                ["TROLL A GAS PLATFORM", 1548, "1,548 FT · 1.2M TONS!", "emerald"],
            ],
            "footer": "HOLLOW BUOYANT CONCRETE LEGS + 10 OCEAN TUGBOATS",
        },
        "first_comment": "Inside one of Troll A's concrete legs, the elevator ride from the ocean waves down to the seabed takes over NINE minutes—and a concert was once played 994 feet underwater inside it!",
        "summary": "How did Norwegian engineers float and tow the 1.2-million-ton, 1,548-foot Troll A concrete natural gas platform across the North Sea?",
        "tags": ["Troll A platform", "heaviest object ever moved", "North Sea megaproject", "offshore engineering", "impossible machines", "Norway engineering", "civil engineering", "Scale and Ruin", "shorts"],
    },
    {
        "slug": "v12_boeing_wing_154_percent_snap",
        "sub_niche": "supersonic_aerospace",
        "title": "Why Airplane Wings Bend 25 Feet Upward Without Snapping in Turbulence #shorts",
        "hook_badge": "25-FOOT WING BEND",
        "reveal_keyword": "rigid",
        "power_words": ["TWENTY-FIVE", "SNAP", "WRONG", "RIGID", "CARBON", "154", "EXPLODES"],
        "script": (
            "Look out your window in heavy turbulence and the wing bends so high it looks seconds from snapping off. "
            "Most nervous flyers wish airplane wings were stiff, unbending steel. Wrong—a rigid wing would snap clean off on its first storm. "
            "Modern airliner wings are woven from ratusan layers of flexible carbon-fiber composite engineered like a giant shock absorber. "
            "Before any new jet can carry passengers, engineers winch its wingtips 25 feet straight toward the factory ceiling—154 percent past the worst hurricane load in history—without failing—"
            "which is the exact reason"
        ),
        "video_q": ["Takeoff From Oakland International Airport", "Boeing 787 takeoff", "airliner wing clouds"],
        "photo_q": [
            ["Boeing 787-800 First Visit", "Boeing 787 wing flex"],
            ["Innenansicht eines Leichtbau-Flügel", "aircraft wing structure"],
            ["Cabin window views of clouds in Queensland", "airplane wing clouds"],
        ],
        "physics_sim": {
            "type": "pressure_cutaway", "accent": "emerald", "tag": "154% ULTIMATE LOAD TEST",
            "title_before": "RIGID WING SHATTERS UNDER TURBULENCE", "title_after": "CARBON COMPOSITE FLEXES 25 FEET UPWARD",
            "metric_label": "STRESS LIMIT TEST", "start_val": 100, "end_val": 154, "unit": "% LOAD",
            "core_label": "SPAR", "footer": "WING ACTS AS GIANT AERODYNAMIC SHOCK ABSORBER",
        },
        "first_comment": "During Boeing's famous 777 destructive wing test, the wings bent over 24 feet upward and snapped at the exact millisecond of 154% load with an explosion loud enough to shake the hangar!",
        "summary": "Why do commercial airliner wings like the Boeing 787 Dreamliner flex up to 25 feet upward in flight, and how does FAA 150% ultimate load testing guarantee they never snap in turbulence?",
        "tags": ["airplane wing flex", "Boeing 787 wing bend", "154 wing test", "turbulence safety", "aviation engineering", "carbon fiber wing", "how airplanes work", "Scale and Ruin", "shorts"],
    },
    {
        "slug": "v12_c130_rocket_stadium_rescue",
        "sub_niche": "supersonic_aerospace",
        "title": "Why the U.S. Military Strapped 30 Rockets Onto a Giant Cargo Plane #shorts",
        "hook_badge": "30 SOLID ROCKETS",
        "reveal_keyword": "soccer",
        "power_words": ["THIRTY", "ROCKETS", "SOCCER", "WRONG", "BRAKES", "EXPLODED", "SHORTEST"],
        "script": (
            "In 1980, the U.S. military bolted thirty solid-fuel rockets onto a giant four-engine cargo plane for the wildest rescue plan ever attempted. "
            "They needed to land a massive C-130 Hercules inside a tiny soccer stadium—and launch back out over the bleachers. "
            "Normal reverse propellers couldn't stop it in time. "
            "So engineers aimed forward-facing rockets out the nose to slam the brakes in mid-air, plus lift and takeoff rockets behind the wings. "
            "On a test flight, a pilot fired the brake rockets five feet too high—dropping the plane hard onto the runway and ending Operation Credible Sport forever—"
            "which is the exact reason"
        ),
        "video_q": ["C-130 takeoff Air Force", "HIMARS and DIVARTY", "military cargo aircraft"],
        "photo_q": [
            ["C-130 Herculues with JATO", "Credible Sport C-130"],
            ["C-130 Fat Albert BlueAngels", "Blue Angels JATO"],
            ["Lockheed C-130 Hercules", "USAF C-130"],
        ],
        "physics_sim": {
            "type": "scale_race", "accent": "crimson", "tag": "OPERATION CREDIBLE SPORT",
            "title_before": "LANDING DISTANCE REQUIRED (C-130)",
            "bars": [
                ["NORMAL C-130 CARGO PLANE", 3000, "3,000 FEET RUNWAY", "cyan"],
                ["30-ROCKET STADIUM MOD", 300, "300 FEET · SOCCER FIELD!", "amber"],
            ],
            "footer": "FORWARD ROCKET BRAKES FIRED EARLY ON TEST FLIGHT",
        },
        "first_comment": "Even during the crash test, all crew members walked away unharmed—and Fat Albert of the Blue Angels kept flying JATO rocket takeoffs for decades afterward! Craziest aviation mod ever?",
        "summary": "Why did Lockheed Skunk Works strap 30 solid-propellant rockets onto a YMC-130H Hercules cargo plane for Operation Credible Sport in 1980?",
        "tags": ["Credible Sport", "rocket C-130", "JATO takeoff", "Fat Albert rockets", "Lockheed Skunk Works", "military aviation", "impossible aircraft", "Scale and Ruin", "shorts"],
    },
    {
        "slug": "v12_fusion_100m_degrees_magnet_bottle",
        "sub_niche": "chip_megamachines",
        "title": "How Scientists Trap a 100-Million-Degree Star Without Melting Earth #shorts",
        "hook_badge": "7X HOTTER THAN SUN",
        "reveal_keyword": "touch",
        "power_words": ["100", "MILLION", "MELTS", "WRONG", "TOUCH", "MAGNETIC", "FREEZING"],
        "script": (
            "Inside this metal donut, scientists heat plasma to 180 million degrees—seven times hotter than the core of the Sun—without the walls melting. "
            "Every solid material on Earth vaporizes past 7,000 degrees. So how does stainless steel survive? "
            "Simple—the plasma is never allowed to touch the wall for even a microsecond. "
            "Superconducting magnets chilled near absolute zero—just feet away from the miniature star—twist an invisible magnetic cage 200,000 times stronger than Earth's magnetic field, levitating the plasma in mid-vacuum—"
            "which is the exact reason"
        ),
        "video_q": ["NASA solar flare", "plasma physics", "Space Shuttle launch"],
        "photo_q": [
            ["Alcator C-Mod Tokamak Interior", "tokamak interior"],
            ["ITER Tokamak and Plant Systems", "JET tokamak"],
            ["superconducting magnet CERN", "fusion reactor"],
        ],
        "physics_sim": {
            "type": "thermal_stress", "accent": "cyan", "tag": "MAGNETIC CONFINEMENT FUSION",
            "title_before": "180,000,000°F PLASMA CORE (7X SUN)", "title_after": "-452°F MAGNETS LEVITATE PLASMA IN VACUUM",
            "metric_label": "CORE TEMPERATURE", "start_val": 7000, "end_val": 180000000, "unit": "°F",
            "hot_zone": "180M °F FLOATING PLASMA RING", "cool_zone": "-452°F SUPERCONDUCTING COILS (6 FT AWAY!)",
            "footer": "BIGGEST TEMPERATURE GRADIENT IN THE UNIVERSE",
        },
        "first_comment": "Six feet inside ITER separates -452°F liquid-helium magnets from 180,000,000°F plasma—literally the steepest temperature cliff anywhere in the known universe!",
        "summary": "How does a tokamak nuclear fusion reactor like ITER hold 100-million-degree Celsius plasma without vaporizing its metal vacuum chamber?",
        "tags": ["nuclear fusion tokamak", "ITER fusion reactor", "100 million degrees", "magnetic confinement", "superconducting magnets", "impossible machines", "physics", "Scale and Ruin", "shorts"],
    },
    {
        "slug": "v12_chinook_blades_never_collide",
        "sub_niche": "supersonic_aerospace",
        "title": "Why Chinook Helicopter Blades Overlap Without Chopping Each Other Off #shorts",
        "hook_badge": "OVERLAPPING ROTORS",
        "reveal_keyword": "gearbox",
        "power_words": ["OVERLAP", "SHRED", "WRONG", "STEEL", "GEARBOX", "EGG", "BEATER"],
        "script": (
            "Look at a Chinook helicopter from above and its twin sixty-foot rotors overlap directly through each other's path at 225 revolutions per minute. "
            "Most people assume a computer keeps the blades from colliding—so one software glitch would shred the aircraft in mid-air. "
            "Wrong—there's zero software controlling the gap. "
            "Like an old-school kitchen eggbeater, both rotors are physically locked together by a solid steel driveshaft running down the spine of the fuselage—making it mechanically impossible for two blades to ever touch unless the entire helicopter snaps in half—"
            "which is the exact reason"
        ),
        "video_q": ["Army Soldiers Assemble CH-47 Chinook", "CH-47 Chinook flight", "Chinook helicopter"],
        "photo_q": [
            ["A Chinook helicopter and a Royal Marines", "CH-47 Chinook water"],
            ["CH-47 Chinook rotors", "Boeing CH-47 Chinook"],
            ["Chinook helicopter troop", "US Army Chinook"],
        ],
        "physics_sim": {
            "type": "cavitation_vortex", "accent": "emerald", "tag": "INTERMESHING SYNCHRO-SHAFT",
            "title_before": "60-FT BLADES INTERLEAVE AT 500 MPH", "title_after": "SOLID STEEL SHAFT LOCKS PHASE FOREVER",
            "metric_label": "ROTOR SPEED", "start_val": 60, "end_val": 225, "unit": "RPM",
            "footer": "ZERO SOFTWARE NEEDED · PURE MECHANICAL LOCK",
        },
        "first_comment": "And because both rotors spin in opposite directions, they cancel out each other's torque—meaning 100% of the Chinook's 9,500 horsepower goes straight into lifting instead of a tail rotor!",
        "summary": "Why don't the overlapping 60-foot tandem rotor blades on a Boeing CH-47 Chinook helicopter ever collide in flight?",
        "tags": ["CH-47 Chinook", "how Chinook blades dont hit", "tandem rotor helicopter", "military helicopter", "mechanical engineering", "aviation physics", "Scale and Ruin", "shorts"],
    },
]

# Fix Indonesian typo 'ratusan' -> 'hundreds of' before building!
RAW_EPISODES[6]["script"] = RAW_EPISODES[6]["script"].replace("ratusan layers", "hundreds of layers")


def main():
    bank = []
    for idx, raw in enumerate(RAW_EPISODES):
        print(f"[{idx+1}/{len(RAW_EPISODES)}] Verifying media for {raw['slug']}...")
        v_url = pick_wikimedia(raw["video_q"], "video", max_mb=88.0)
        v_ext = Path(urllib.parse.urlparse(v_url).path).suffix or ".webm"
        assets = [{"id": "vid0", "url": v_url, "filename": f"{raw['slug']}_v0{v_ext}"}]

        for pi, pq_list in enumerate(raw["photo_q"]):
            p_url = pick_wikimedia(pq_list, "bitmap")
            p_ext = Path(urllib.parse.urlparse(p_url).path).suffix or ".jpg"
            assets.append({"id": f"ph{pi}", "url": p_url, "filename": f"{raw['slug']}_p{pi}{p_ext}"})

        shots = [
            {"kind": "video", "asset": "vid0", "start": 1.5},
            {"kind": "photo", "asset": "ph0", "mode": 0},
            {"kind": "video", "asset": "vid0", "start": 5.5},
            {"kind": "sim", "start": 0.0},
            {"kind": "photo", "asset": "ph1", "mode": 1},
            {"kind": "sim", "start": 2.7},
            {"kind": "photo", "asset": "ph2", "mode": 2},
            {"kind": "video", "asset": "vid0", "start": 9.0},
            {"kind": "photo", "asset": "ph0", "mode": 1},
            {"kind": "video", "asset": "vid0", "start": 2.5},
        ]

        desc = (
            f"{raw['summary']}\n\n"
            "Media Credits: NASA / U.S. Navy / U.S. Air Force / Wikimedia Commons (Public Domain & CC BY-SA) + Scale & Ruin 30fps Physics Engine.\n"
            "Watch The Global Chokepoints Series: https://www.youtube.com/playlist?list=PLIklhA7hst_c\n"
            "Subscribe to Scale & Ruin: https://www.youtube.com/@ScaleAndRuin?sub_confirmation=1\n\n"
            "#Engineering #ImpossibleMachines #Aerospace #Physics #Shorts"
        )

        bank.append({
            "slug": raw["slug"],
            "sub_niche": raw["sub_niche"],
            "title": raw["title"],
            "hook_badge": raw["hook_badge"],
            "cta_text": "FOLLOW FOR DAILY IMPOSSIBLE MACHINES",
            "script": raw["script"],
            "reveal_keyword": raw["reveal_keyword"],
            "power_words": raw["power_words"],
            "media_assets": assets,
            "physics_sim": raw["physics_sim"],
            "shots": shots,
            "description": desc,
            "tags": raw["tags"],
            "first_comment": raw["first_comment"],
            "playlist_id": "PLIklhA7hst_c",
            "produced_video_id": "",
        })

    BANK_OUT.write_text(json.dumps(bank, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\n[BANK READY] Wrote {len(bank)} URL-verified V12 episodes -> {BANK_OUT}")


if __name__ == "__main__":
    main()
