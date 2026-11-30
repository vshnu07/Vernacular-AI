from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.entities import Lesson, Quiz, Subject, Topic

SUBJECT_DATA = [
    ("mathematics", "Mathematics", None),
    ("science", "Science & Environmental Studies", None),
    ("english", "English", None),
    ("telugu", "Telugu", "తెలుగు"),
    ("social-studies", "Social Studies", None),
]

LESSON_DATA = [
    ("mathematics", 3, "en", "Fractions are equal parts", """Imagine sharing one roti equally between four friends. First, split it into four pieces that are the same size. One of those pieces is one quarter, written 1/4. If the pieces are not equal, they are not fair fourths.

In 1/4, the bottom number 4 tells how many equal pieces make the whole. The top number 1 tells how many pieces we have. If you take two of the four pieces, you have 2/4.

Try it: draw a circle, divide it into four equal parts, and shade one part. Say the fraction aloud.""", "Numbers and fractions"),
    ("mathematics", 3, "en", "Place value in three-digit numbers", """A digit's place tells us what it is worth. In a three-digit number, the places from right to left are ones, tens, and hundreds.

Look at 352. The 2 is in the ones place, so it means 2. The 5 is in the tens place, so it means 50. The 3 is in the hundreds place, so it means 300. We can split the number into 300 + 50 + 2.

Try it: in 426, how many hundreds, tens, and ones do you see?""", "Place value"),
    ("mathematics", 3, "en", "Multiplication makes equal groups", """Multiplication is a quick way to count equal groups. Imagine 4 bags with 3 guavas in each bag. We can count them by adding 3 + 3 + 3 + 3, which equals 12.

That is also 4 groups of 3, written 4 × 3 = 12. The first number tells how many groups there are. The second tells how many things are in each group.

Try it: draw 5 plates and put 2 dots on each plate. Count the dots and write the multiplication sentence.""", "Multiplication"),
    ("science", 3, "en", "What helps a seed grow?", """A seed is a tiny beginning of a new plant. Many seeds need water, air, and suitable warmth to begin growing. The soil can hold the plant in place and provide water and minerals.

When a seed sprouts, roots usually grow down into the soil and a shoot grows upward. As the young plant grows leaves, it uses sunlight, air, and water to make its own food. Different plants grow in different ways.

Try it with an adult: place one seed in damp cotton and another in dry cotton. Watch them for a few days and describe what changes. Do not eat unknown seeds or plants.""", "Plants and living things"),
    ("science", 3, "en", "Where does rainwater go?", """Water keeps moving around Earth in a repeating journey called the water cycle. The Sun warms water in oceans, lakes, and puddles. Some of the water changes into invisible water vapour and rises into the air. This step is called evaporation.

Higher in the air, the vapour cools and forms tiny drops that gather into clouds. This is condensation. When the drops become heavy, water falls as rain. Rain may soak into the ground or flow into streams, rivers, and lakes.

Try it: after a rainy day, look for a puddle in a safe place. Check later to see if it has changed. The Sun and moving air help water return to the air.""", "Water around us"),
    ("science", 3, "en", "Solids, liquids, and gases", """Materials can be solids, liquids, or gases. A solid, like a book or a stone, keeps its shape unless someone changes it. A liquid, like water, can flow and takes the shape of its container.

Air is a gas. We usually cannot see it, but it is around us and takes up space. A balloon gets bigger when air goes inside it. Water can also change: when it gets cold enough it freezes into ice, and when heated it can become water vapour.

Try it: look at an ice cube as it melts in a bowl. It changes from a solid to a liquid. Ask an adult to help if you are using anything hot.""", "Materials around us"),
    ("english", 3, "en", "Describing words", """A describing word gives us more information about a person, place, animal, or thing. In “the small green frog,” the words small and green help us picture the frog. They tell us more about its size and colour.

Describing words can tell us what something looks like, feels like, sounds like, or how many there are. For example: a soft pillow, a loud bell, and three pencils. Adding a describing word can make a sentence clearer.

Try it: choose an object near you. Say its name, then add two describing words. For example: “a round, red ball.”""", "Words and sentences"),
    ("english", 3, "en", "Naming words", """A naming word names a person, place, animal, or thing. In “The teacher reads a book,” teacher names a person and book names a thing. Other examples are sister, school, dog, and pencil.

Some names tell us about a particular person or place, like Ravi or Hyderabad. These special names begin with a capital letter. Other naming words, like boy or city, are general names.

Try it: look around your classroom and name one person, one place, one animal, and one thing. Use each naming word in a short sentence.""", "Naming words"),
    ("english", 3, "en", "Capital letters and sentence marks", """A sentence begins with a capital letter. A statement usually ends with a full stop. For example: “The bird can fly.” The capital T starts the sentence, and the full stop shows that the idea is finished.

A question ends with a question mark: “Can the bird fly?” A sentence that shows strong feeling may end with an exclamation mark: “What a tall tree!” These marks help readers understand how a sentence should sound.

Try it: write one sentence about a plant, then check its first letter and its ending mark.""", "Sentence basics"),
    ("social-studies", 3, "en", "People in a community", """A community is a group of people who live, learn, or work together in a place. A neighbourhood is one kind of community. It may have homes, a school, shops, a park, and a clinic.

People do different jobs that help others. A teacher helps children learn. A shopkeeper sells useful things. A doctor or nurse helps care for people who are sick. Many people also help by keeping shared places clean and safe.

Try it: name one person who helps your community. What do they do, and how does it help others?""", "People and places"),
    ("social-studies", 3, "en", "Finding places on a simple map", """A map is a drawing that shows places from above. It can help us find a route or understand where things are. Maps use small symbols because it would be difficult to draw every real object.

A map key explains what each symbol means. For example, a tree symbol might show a park. Directions such as left, right, near, and far help us describe places. Some maps also use north, south, east, and west.

Try it: draw a simple map from your classroom door to your desk. Add a small key to explain one symbol you used.""", "Maps and directions"),
    ("social-studies", 3, "en", "Natural and built surroundings", """Our surroundings include the things and places near us. A hill, river, tree, and bird are parts of nature. A road, bridge, house, and school are built by people.

People depend on natural things such as air and water. We also use buildings and roads to live, travel, and learn. We can care for our surroundings by putting rubbish in the right place, saving water, and looking after shared spaces.

Try it: make two small lists: things near your home that are part of nature, and things people built.""", "Our surroundings"),
    ("telugu", 3, "te", "తెలుగు అక్షరాలు", """తెలుగు అక్షరాలలో అచ్చులు, హల్లులు ఉంటాయి. అ, ఆ, ఇ, ఈ అచ్చులకు ఉదాహరణలు. క, గ, చ, ట హల్లులకు ఉదాహరణలు. అక్షరాలను పలుకుతూ, వాటి ఆకారాలను గుర్తించడం చదవడం నేర్చుకునే మొదటి అడుగు.

అక్షరాలు కలిసినప్పుడు పదాలు ఏర్పడతాయి. ఉదాహరణకు, “అమ్మ” అనే పదాన్ని నెమ్మదిగా పలికి అందులోని అక్షరాలను గమనించు. కొన్ని అక్షరాల శబ్దాలు దగ్గరగా అనిపించవచ్చు, కాబట్టి గురువు పలికినట్టు విని మళ్లీ ప్రయత్నించు.

చిన్న అభ్యాసం: అ, ఆ, ఇ, ఈ అక్షరాలను ఒక్కోసారి రాసి, ప్రతి అక్షరంతో మొదలయ్యే ఒక పదం చెప్పు.""", "తెలుగు అక్షరాలు"),
    ("telugu", 3, "te", "పదాలు మరియు వాక్యాలు", """అర్థం చెప్పే అక్షరాల సమూహాన్ని పదం అంటాం. ఉదాహరణకు, “పుస్తకం” ఒక పదం. కొన్ని పదాలు కలిసి ఒక పూర్తి భావాన్ని చెప్పినప్పుడు వాక్యం అవుతుంది.

“రవి బంతి ఆడాడు.” ఈ వాక్యంలో రవి ఎవరో చెబుతుంది, బంతి ఏమిటో చెబుతుంది, ఆడాడు ఏం చేశాడో చెబుతుంది. వాక్యం చివర పూర్తి విరామం పెడతాం.

చిన్న అభ్యాసం: “పిల్లి” అనే పదంతో ఒక చిన్న వాక్యం చెప్పు. ఆ వాక్యం ఎవరి గురించి, ఏం చెబుతోందో గుర్తించు.""", "పదాలు మరియు వాక్యాలు"),
    ("telugu", 3, "te", "కథను క్రమంగా చెప్పడం", """కథలో జరిగిన విషయాలను సరైన క్రమంలో చెబితే వినేవారికి సులభంగా అర్థమవుతుంది. ముందు ఏమైంది, తర్వాత ఏమైంది, చివరికి ఏమైంది అని ఆలోచించు.

ఉదాహరణకు, ఒక పిల్లవాడు విత్తనం నాటాడు. తర్వాత దానికి నీళ్లు పోశాడు. కొంతకాలానికి చిన్న మొక్క వచ్చింది. ఈ మూడు విషయాలను ముందు, తర్వాత, చివర అనే క్రమంలో చెప్పవచ్చు.

చిన్న అభ్యాసం: నువ్వు ఈ రోజు చేసిన ఒక పనిని మూడు చిన్న వాక్యాల్లో చెప్పు—మొదట, తర్వాత, చివర.""", "కథ చెప్పడం"),
]

QUIZ_DATA = [
    ("mathematics", "Numbers and fractions", "Fractions and number sense", "beginner", [
        {"prompt": "One of four equal pieces is called…", "options": ["one half", "one quarter", "one whole"], "correct_index": 1, "explanation": "One piece out of four equal pieces is one quarter, written 1/4."},
        {"prompt": "Which shape has three sides?", "options": ["Triangle", "Rectangle", "Circle"], "correct_index": 0, "explanation": "A triangle has three straight sides."},
        {"prompt": "What is 6 + 7?", "options": ["12", "14", "13"], "correct_index": 2, "explanation": "Six plus seven equals thirteen. Count on seven steps from six."},
        {"prompt": "In 352, what is the value of the digit 5?", "options": ["5", "50", "500"], "correct_index": 1, "explanation": "The 5 is in the tens place, so its value is 5 tens, or 50."},
        {"prompt": "There are 4 bags with 3 guavas in each. How many guavas are there?", "options": ["7", "12", "43"], "correct_index": 1, "explanation": "Four equal groups of three make 3 + 3 + 3 + 3 = 12."},
    ]),
    ("science", "Plants and living things", "Plants and water quiz", "beginner", [
        {"prompt": "What does a seed commonly need to begin growing?", "options": ["Water, air, and suitable warmth", "Only a loud sound", "A plastic cover forever"], "correct_index": 0, "explanation": "Many seeds need water, air, and suitable warmth to sprout. Needs can vary by plant."},
        {"prompt": "Which part usually takes in water from the soil?", "options": ["Roots", "Flower petals", "Fruit"], "correct_index": 0, "explanation": "Roots anchor many plants and take in water and minerals from the soil."},
        {"prompt": "What is evaporation?", "options": ["Water vapour cooling into drops", "Liquid water changing into water vapour", "Rain falling from clouds"], "correct_index": 1, "explanation": "When the Sun warms liquid water and it changes into water vapour, it is evaporation."},
        {"prompt": "What can happen when water vapour cools in the air?", "options": ["It can form tiny drops", "It becomes soil", "It disappears from Earth"], "correct_index": 0, "explanation": "Cooling water vapour can condense into tiny liquid drops that help form clouds."},
        {"prompt": "Which is a gas around us?", "options": ["A stone", "Air", "Ice"], "correct_index": 1, "explanation": "Air is a mixture of gases. We usually cannot see it, but it takes up space."},
    ]),
    ("english", "Words and sentences", "English words and sentences", "beginner", [
        {"prompt": "Which word describes the frog in ‘the small green frog’?", "options": ["frog", "small", "the"], "correct_index": 1, "explanation": "Small tells us more about the frog, so it is a describing word."},
        {"prompt": "Which word names a person?", "options": ["teacher", "quickly", "blue"], "correct_index": 0, "explanation": "Teacher names a person. Quickly tells how an action happens, and blue describes a colour."},
        {"prompt": "Which mark usually ends a question?", "options": ["Full stop (.)", "Question mark (?)", "Comma (,)"], "correct_index": 1, "explanation": "A question mark goes at the end of a written question."},
        {"prompt": "Which sentence begins with a capital letter and ends correctly?", "options": ["the bird can fly.", "The bird can fly.", "The bird can fly"], "correct_index": 1, "explanation": "A sentence begins with a capital letter. This statement ends with a full stop."},
        {"prompt": "Which is a special name that begins with a capital letter?", "options": ["city", "Ravi", "boy"], "correct_index": 1, "explanation": "Ravi is a particular person's name, so it starts with a capital letter."},
    ]),
    ("social-studies", "People and places", "Our community and maps", "beginner", [
        {"prompt": "What is a community?", "options": ["People who live, learn, or work together", "Only one building", "A kind of weather"], "correct_index": 0, "explanation": "A community is a group of people connected by a place or shared activities."},
        {"prompt": "Who can help children learn at school?", "options": ["A teacher", "A map key", "A bridge"], "correct_index": 0, "explanation": "Teachers help children learn. Many other community members help in different ways too."},
        {"prompt": "What does a map key explain?", "options": ["What map symbols mean", "How old a map is", "The weather tomorrow"], "correct_index": 0, "explanation": "A map key tells us what the symbols on that map represent."},
        {"prompt": "Which is part of nature?", "options": ["A river", "A road", "A bridge"], "correct_index": 0, "explanation": "A river is a natural feature. Roads and bridges are built by people."},
        {"prompt": "Which action helps care for shared surroundings?", "options": ["Leaving rubbish in a park", "Saving water", "Damaging a sign"], "correct_index": 1, "explanation": "Saving water is one simple way to care for resources we share."},
    ]),
]


def seed_catalog(db: Session) -> None:
    subjects = {subject.slug: subject for subject in db.scalars(select(Subject)).all()}
    for slug, name, name_te in SUBJECT_DATA:
        if slug not in subjects:
            subject = Subject(slug=slug, name=name, name_te=name_te)
            db.add(subject)
            subjects[slug] = subject
    db.flush()

    existing_lessons = {}
    existing_rows = db.execute(
        select(Subject.slug, Topic.grade, Lesson.title, Lesson)
        .join(Topic, Topic.subject_id == Subject.id)
        .join(Lesson, Lesson.topic_id == Topic.id)
        .order_by(Lesson.id)
    ).all()
    for slug, grade, title, lesson in existing_rows:
        existing_lessons.setdefault((slug, grade, title), lesson)
    for slug, grade, language, title, content, topic_label in LESSON_DATA:
        subject = subjects[slug]
        lesson_key = (slug, grade, title)
        topic = db.scalar(
            select(Topic).where(
                Topic.subject_id == subject.id,
                Topic.grade == grade,
                Topic.title == topic_label,
            )
        )
        if topic is None:
            topic = Topic(subject_id=subject.id, grade=grade, title=topic_label, description=title)
            db.add(topic)
            db.flush()
        source_label = "App-authored Telugu draft; needs fluent-speaker review; not a textbook" if language == "te" else "Vernacular AI starter lesson (not a textbook)"
        existing_lesson = existing_lessons.get(lesson_key)
        if existing_lesson is not None:
            existing_lesson.content = content
            existing_lesson.language = language
            existing_lesson.source_label = source_label
            continue
        lesson = Lesson(topic_id=topic.id, title=title, content=content, language=language, source_label=source_label)
        db.add(lesson)
        existing_lessons[lesson_key] = lesson

    for subject_slug, topic_label, title, difficulty, questions in QUIZ_DATA:
        subject = subjects[subject_slug]
        topic_id = db.scalar(select(Topic.id).where(Topic.subject_id == subject.id, Topic.grade == 3, Topic.title == topic_label))
        if topic_id is None:
            topic = Topic(subject_id=subject.id, grade=3, title=topic_label, description=title)
            db.add(topic)
            db.flush()
            topic_id = topic.id
        quiz = db.scalar(select(Quiz).where(Quiz.title == title))
        if quiz is None:
            db.add(Quiz(topic_id=topic_id, title=title, difficulty=difficulty, questions=questions))
        else:
            quiz.topic_id = topic_id
            quiz.difficulty = difficulty
            quiz.questions = questions
    db.commit()
