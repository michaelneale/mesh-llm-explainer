from timing import TOTAL_FRAMES, frame

_STARTS = {
    "question": 1,
    "mesh": frame("That's okay", -0.15),
    "routing": frame("You ask your own", -0.35),
    "friends": frame("Any machine", -0.35),
    "code": frame("This one's great", -0.35),
    "medicine": frame("That one knows", -0.15),
    "offline": frame("And if one", -0.12),
    "split": frame("But what if", -0.35),
    "laps": frame("There's a catch", -0.3),
    "guessing": frame("So there's a trick", -0.3),
    "inkling": frame("Here is an example", -0.35),
    "typing": frame("Like this", -0.1),
    "speeds": frame("With guessing", -0.25),
    "home": frame("So your laptop", -0.35),
    "logo": frame("Together", -0.2),
}
_ENDS = [start - 1 for start in list(_STARTS.values())[1:]] + [TOTAL_FRAMES]

SHOTS = {name: (start, end) for (name, start), end in zip(_STARTS.items(), _ENDS)}

if __name__ == "__main__":
    print(*SHOTS)
