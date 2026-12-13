"""Writes tools/gen/sounds.json: what each creature sounds like when it is petted, as a text prompt
for the sound model (tools/gen/gen_voices.py paints them with Stable Audio Open in ComfyUI), or
null for the few that make no sound (they keep the heart chime).

A prompt per archetype, and one per species where its call is its own (a hyena laughs, a howler
monkey howls). The memes and Terror get generic sounds: never anyone's real voice."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
TAIL = ', single short call, close up wildlife field recording, clean, no music, no speech'

ARCH = {
    'cat': 'a big cat growling and chuffing', 'zebra': 'a horse whinnying and snorting',
    'giraffe': None, 'elephant': 'an elephant trumpeting', 'rhino': 'a rhinoceros snorting and grunting',
    'hippo': 'a hippopotamus grunting honk', 'croc': 'a crocodile deep hissing growl',
    'wader': 'a large wading bird croaking call', 'small': 'a small mammal chittering and squeaking',
    'dog': 'a wild dog yipping and barking', 'flightless': 'a large flightless bird booming low call',
    'bovine': 'a buffalo bellowing moo', 'pig': 'a wild pig grunting and oinking',
    'armadillo': 'a small animal sniffing and snuffling', 'antelope': 'an antelope snorting alarm bark',
    'camel': 'a camel grumbling groan', 'scorpion': None, 'primate': 'a monkey hooting and chattering',
    'parrot': 'a parrot squawking', 'lizard': 'a lizard short hiss', 'snake': 'a snake hissing',
    'bird': 'a songbird chirping and singing', 'raptor': 'an eagle screeching cry', 'turtle': 'a tortoise slow hissing breath',
    'bear': 'a bear growling grunt', 'frog': 'a frog croaking', 'fish': None,
    'sloth': 'a sloth high pitched squeak', 'manatee': 'a manatee underwater squeak chirp',
    'dolphin': 'a dolphin clicking and whistling', 'penguin': 'a penguin braying call',
    'spirit': 'a ghostly eerie wail echo', 'wisp': 'a magical crackling fire whoosh with chimes',
    'spider': 'a spider skittering clicks', 'bat': 'a bat high pitched squeaking',
    'plesio': 'a huge sea creature deep moaning call', 'octopus': 'a giant sea monster bubbling gurgle',
}

SPECIES = {
    1: 'a lion roaring', 4: 'a cheetah chirping purr', 12: 'a hyena laughing whoop',
    13: 'an ostrich booming hiss', 15: 'a warthog grunting squeal', 16: 'a wildebeest grunting gnu call',
    18: 'an aardvark snuffling grunt', 21: 'a serval cat meow hiss', 22: 'a porcupine rattling quills and grunt',
    23: 'a jackal yipping howl', 24: 'a honey badger growling hiss', 25: 'an african wild dog twittering yips',
    29: 'a fennec fox yipping squeal', 30: 'a camel grumbling bellow', 33: 'a chimpanzee pant hoot screaming',
    35: 'a lemur purring grunt', 36: 'a baboon barking wahoo', 41: 'a rock hyrax squeaky whistling call',
    44: 'a hornbill honking call', 48: 'a tortoise slow hissing breath', 57: 'a small owl whistling hoot',
    62: 'a vulture hiss', 63: 'a vulture hiss and grunt', 64: 'a vulture hiss',
    66: 'a bustard deep booming call', 77: None, 73: None, 79: None, 38: None, 112: None,
    113: None, 114: None, 115: None, 194: None, 185: None, 136: None, 3: None,
    78: 'a gecko chirping clicks', 89: 'a bushbaby crying wail', 91: 'a galago croaking call',
    96: 'a spotted hyena whooping laugh', 97: 'a striped hyena growl', 98: 'a brown hyena growling',
    99: 'an aardwolf clucking growl', 100: 'a kinkajou squeaking bark', 101: 'a coati chirping grunt',
    104: 'a ferret dooking chatter', 110: 'an african wild dog twittering yips', 111: 'a caracal cat hiss and growl',
    119: 'a skimmer bird yapping calls', 120: 'a seagull calling', 121: 'a seagull laughing call',
    123: 'a kingfisher rattling call', 124: 'a cormorant croaking grunt', 130: 'a shoebill bill clattering',
    131: 'a giant beast deep grunting roar', 132: 'a sabertooth cat roaring', 133: 'a hyena laughing whoop',
    135: 'a rhinoceros snorting', 137: 'an elephant trumpeting', 138: 'an elephant deep rumbling trumpet',
    139: 'a hippopotamus grunting honk', 144: 'a gelada monkey chattering', 145: 'a mandrill grunting bark',
    146: 'a tiger roaring', 147: 'a panda bleating', 148: 'a red panda squeaking twitter',
    149: 'a snow leopard chuffing', 151: 'an orangutan long call', 152: 'a gibbon whooping song',
    153: 'a macaque screeching', 157: 'a dhole whistling yips', 159: 'a raccoon dog whining',
    160: 'a yak grunting', 167: 'a saiga antelope nasal bellow', 169: 'a wild boar grunting',
    170: 'a tapir whistling squeak', 171: 'a peacock calling loud', 172: 'a pheasant crowing call',
    173: 'a crane bugling call', 174: 'a duck quacking', 175: 'a goose honking',
    176: 'an eagle screeching cry', 177: 'an owl hooting', 178: 'a laughingthrush laughing song',
    180: 'a komodo dragon hissing', 181: 'a king cobra growling hiss', 184: 'a tokay gecko calling to-kay',
    189: 'a giant salamander barking squeak', 190: 'a tree frog chirping croak', 191: None, 192: None, 193: None,
    195: 'a fruit bat screeching squeaks', 196: 'a slow loris whistle squeak', 197: 'a tarsier high squeak',
    198: 'a binturong chuckling grunt', 199: 'a horse whinnying', 201: 'a jaguar growling roar',
    202: 'a macaw squawking', 204: 'a toucan croaking call', 206: 'a capybara purring clicks',
    207: 'a harpy eagle screaming whistle', 208: 'a condor hissing', 209: 'a llama humming',
    210: 'an alpaca humming', 211: 'a puma screaming', 212: 'a piranha barking croak',
    213: 'a small frog buzzing chirp', 216: 'a giant otter screaming chatter', 217: 'a howler monkey howling roar',
    219: 'an ocelot meow growl', 220: 'a capuchin monkey chirping', 221: 'a bear huffing growl',
    222: 'an anteater snuffling', 224: 'an armadillo grunting snuffle', 225: 'a caiman growling hiss',
    227: 'a peccary grunting', 229: 'an agouti squeaking bark', 230: 'a paca barking grunt',
    232: 'a margay cat meow', 233: 'a maned wolf roar bark', 234: 'a bush dog whining squeaks',
    237: 'a jaguar roaring', 239: 'a sabertooth cat roaring', 241: 'a giant snake loud hissing',
    247: 'a terror bird screeching', 248: 'a terror bird screeching', 268: 'a hoatzin wheezing croak',
    273: 'a screamer bird honking scream', 277: 'a quail calling', 278: 'a tinamou whistling call',
    280: 'a chachalaca loud chattering', 282: 'a limpkin wailing cry', 283: 'a trumpeter bird booming',
    286: 'a hummingbird chirping', 297: 'a cuckoo calling', 299: 'an owl tapping hoot',
    303: 'a woodpecker calling', 307: 'a canary singing', 304: 'a flycatcher bird chirping',
    313: 'a bellbird loud clang call', 317: 'a pelican grunting', 318: 'a frigatebird rattling',
    319: 'a booby whistling honk', 321: 'an anhinga clicking croak', 322: 'a gannet harsh calls',
    323: 'a penguin braying', 324: 'a seabird whistling call', 325: 'a petrel croaking',
    80: 'a tortoise slow hissing breath', 108: 'a polecat chattering hiss', 272: 'a sunbittern hissing whistle',
    93: 'a civet cat coughing growl', 94: 'a palm civet hissing growl', 37: 'a genet cat hiss',
    # legends: their own mythic voices
    329: 'a man whistling a long eerie whistle at night', 330: 'a woman sobbing and weeping loudly, crying in grief',
    331: 'a crackling fire whoosh with ghostly laugh', 332: 'a horse galloping hoofbeats and whinny',
    333: 'a crocodile growl mixed with a deep laugh', 334: 'a mule braying with iron horseshoes clanking',
    335: 'a horse neighing echo', 336: 'a rooster crowing creepy', 338: 'a snake hissing in water',
    340: 'a frog croaking', 342: 'an eagle screeching cry', 345: 'a bull bellowing with drums',
    346: 'a laughing falcon calling', 348: 'a feathered serpent hiss with wind', 349: 'a jaguar roaring',
    350: 'a bat demon screeching', 351: 'an owl hooting eerie', 354: 'a dog howling',
    356: 'a sea monster crocodile roar', 357: 'a hummingbird chirping', 358: 'a coyote howling',
    361: 'a condor wing whoosh and hiss', 364: 'a dolphin whistling', 365: 'a huge beast roaring',
    366: 'a bigfoot howl whoop', 367: 'a deep sea creature moan', 368: 'a yeti roaring howl',
    370: 'a creature hissing growl', 371: 'a rabbit squeak', 372: 'a horse whinny with wing flaps',
    373: 'an eagle screech mixed with a lion roar', 374: 'three dogs barking at once',
    375: 'many snakes hissing together', 376: 'a phoenix fire whoosh and bird call',
    377: 'a magical horse whinny with chimes', 378: 'a lion roar echo in a temple',
    379: 'a jackal howling', 380: 'a giant wolf howling', 381: 'a horse whinny gallop',
    382: 'a fox scream yip', 383: 'a magical deer call with chimes', 384: 'a huge eagle screech',
    385: 'a whale song',
}

MEMES = ['a man laughing heartily', 'a crowd cheering', 'a man shouting hey', 'a man laughing', 'a woman laughing',
         'a cartoon gasp', 'a man shouting angrily, comical', 'a comic slide whistle', 'a party horn and cheering',
         'a baby laughing', 'a cartoon boing', 'a man saying ugh disgusted, comical', 'a car horn honk',
         'a truck horn honk', 'a man whistling', 'a man laughing loudly', 'a woman shouting eh eh eh, comical',
         'a woman laughing', 'glasses clinking and cheering', 'a bubble gum pop', 'a woman screaming, comical',
         'a rimshot drum joke', 'people arguing and shouting']
TERROR = ['a little girl giggling softly', 'a ghostly nun whisper hiss', 'a man with a deep voice laughing evilly',
          'a monster groaning', 'a mummy groaning moan', 'a werewolf howling', 'a horse neigh and sword unsheathing',
          'an old woman witch cackling with evil laughter', 'crows cawing and wind', 'a man groaning like a zombie', 'a ghost moaning wooo',
          'a man laughing maniacally like an evil clown', 'a bat screeching', 'a spider skittering hiss', 'a pumpkin monster growl',
          'a stone golem rumbling roar', 'a woman screaming and wailing', 'bones rattling', 'a crow cawing',
          'a black cat hissing', 'a child laughing creepily', 'heavy breathing behind a mask',
          'a man laughing sinisterly', 'a ghost girl rasping croak', 'an eerie low hum', 'a squeaky creepy laugh',
          'tv static and a creaking croak']


def main():
    out = {}
    for f in ('animals', 'legends'):
        for a in json.load(open(os.path.join(HERE, f + '.json'), encoding='utf-8')):
            p = SPECIES.get(a['id'], ARCH.get(a['arch'], 'an animal calling'))
            out[a['id']] = p and p + TAIL
    for i, p in enumerate(MEMES):
        out[386 + i] = p + ', short cartoon sound effect, clean, no music'
    for i, p in enumerate(TERROR):
        out[409 + i] = p + ', short horror sound effect, clean, no music'
    assert len(out) == 435 and sorted(out) == list(range(1, 436))
    json.dump({str(k): v for k, v in sorted(out.items())}, open(os.path.join(HERE, 'sounds.json'), 'w'), indent=1)
    print(sum(v is None for v in out.values()), 'silent')


if __name__ == '__main__':
    main()
