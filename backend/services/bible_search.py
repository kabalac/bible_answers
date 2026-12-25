import math
import re
from collections import Counter

import chromadb
from dotenv import load_dotenv

from services.llm_service import LLMService


load_dotenv()


class BibleSearch:

    # ============================================================
    # EMOTIONAL NEEDS
    # ============================================================

    EMOTION_THEMES = {
        "afraid": {
            "positive": [
                "courage",
                "do not fear",
                "God is with you",
                "God's presence",
                "protection",
                "strength",
                "peace",
                "refuge",
                "help",
            ],
            "negative": [
                "fear comes",
                "fear came",
                "terrified",
                "horror",
                "afraid of",
                "trembling",
            ],
        },

        "fear": {
            "positive": [
                "courage",
                "do not fear",
                "God is with you",
                "God's presence",
                "protection",
                "strength",
                "peace",
                "refuge",
                "help",
            ],
            "negative": [
                "fear comes",
                "fear came",
                "terrified",
                "horror",
                "afraid of",
                "trembling",
            ],
        },

        "sad": {
            "positive": [
                "comfort",
                "hope",
                "joy",
                "peace",
                "God's presence",
                "God is near",
                "healing",
                "consolation",
            ],
            "negative": [
                "desolate",
                "despair",
                "deep sorrow",
                "weeping",
                "mourning",
            ],
        },

        "lonely": {
            "positive": [
                "God is with you",
                "God's presence",
                "never alone",
                "God is near",
                "companionship",
                "comfort",
                "belonging",
                "with you",
            ],
            "negative": [
                "left alone",
                "alone",
                "forsaken",
                "abandoned",
                "desolate",
            ],
        },

        "confused": {
            "positive": [
                "wisdom",
                "understanding",
                "guidance",
                "clarity",
                "direction",
                "knowledge",
                "God gives wisdom",
                "instruction",
            ],
            "negative": [
                "confusion",
                "confused",
                "bewildered",
                "strange things",
                "perplexed",
            ],
        },

        "overwhelmed": {
            "positive": [
                "strength",
                "rest",
                "peace",
                "refuge",
                "God's help",
                "God is our refuge",
                "God is with you",
                "comfort",
                "cast your burden",
                "help",
            ],
            "negative": [
                "overwhelmed",
                "desolate",
                "crushed",
                "faint",
                "weary",
                "troubled",
                "despair",
            ],
        },

        "ashamed": {
            "positive": [
                "forgiveness",
                "mercy",
                "grace",
                "restoration",
                "cleansing",
                "redeemed",
                "righteousness",
                "not condemned",
                "forgiven",
            ],
            "negative": [
                "shame",
                "ashamed",
                "condemnation",
                "condemned",
                "guilt",
            ],
        },

        "lost": {
            "positive": [
                "guidance",
                "direction",
                "God's presence",
                "shepherd",
                "way",
                "path",
                "lead me",
                "guide me",
                "wisdom",
            ],
            "negative": [
                "lost",
                "wandering",
                "strayed",
                "darkness",
                "perishing",
            ],
        },

        "worried": {
            "positive": [
                "peace",
                "do not worry",
                "God's care",
                "future hope",
                "hope",
                "provision",
                "trust",
                "God will provide",
            ],
            "negative": [
                "worry",
                "anxious",
                "trouble",
                "fear",
            ],
        },

        "anxious": {
            "positive": [
                "peace",
                "comfort",
                "God's care",
                "do not worry",
                "strength",
                "rest",
                "trust",
            ],
            "negative": [
                "anxiety",
                "anxious",
                "trouble",
                "fear",
            ],
        },

        "disappointed": {
            "positive": [
                "hope",
                "encouragement",
                "faith",
                "trust",
                "perseverance",
                "strength",
                "God's faithfulness",
            ],
            "negative": [
                "disappointed",
                "disappointment",
                "failure",
                "rejected",
                "rejection",
            ],
        },

        "happy": {
            "positive": [
                "joy",
                "thankfulness",
                "celebration",
                "praise",
                "gladness",
                "rejoicing",
                "blessing",
            ],
            "negative": [
                "sorrow",
                "mourning",
                "grief",
            ],
        },
    }

    # ============================================================
    # GENERAL NEGATIVE LANGUAGE
    # ============================================================

    GENERAL_NEGATIVE_PATTERNS = [
        "punishment",
        "destroy",
        "destruction",
        "wrath",
        "condemn",
        "condemned",
        "curse",
        "cursed",
        "perish",
        "woe",
        "vengeance",
        "judgment",
        "terror",
        "terrified",
        "horror",
        "despair",
    ]

    # ============================================================
    # INITIALIZATION
    # ============================================================

    def __init__(self):

        print("Loading Bible search service...")

        self.client = chromadb.PersistentClient(
            path="data/chroma_db"
        )

        self.collection = self.client.get_collection(
            name="bible_verses"
        )

        self.llm = LLMService()

        print(
            f"Bible search ready. "
            f"{self.collection.count()} verses available."
        )


    # ============================================================
    # DETECT EMOTIONAL CATEGORY
    # ============================================================

    def detect_emotion(self, feeling):

        text = feeling.lower().strip()

        # Order matters: specific phrases first.
        if "worried" in text or "worry" in text:
            return "worried"

        if "anxious" in text or "anxiety" in text:
            return "anxious"

        if "overwhelmed" in text:
            return "overwhelmed"

        if "ashamed" in text or "shame" in text:
            return "ashamed"

        if "lonely" in text or "alone" in text:
            return "lonely"

        if "confused" in text or "confusion" in text:
            return "confused"

        if "afraid" in text or "fear" in text:
            return "afraid"

        if "disappointed" in text:
            return "disappointed"

        if "lost" in text:
            return "lost"

        if "sad" in text or "unhappy" in text:
            return "sad"

        if "happy" in text or "joyful" in text:
            return "happy"

        return None

    # ============================================================
    # BUILD EXPANDED QUERY
    # ============================================================

    def build_search_query(self, feeling):

        emotion = self.detect_emotion(feeling)

        if not emotion:
            return feeling.strip().lower()

        themes = self.EMOTION_THEMES[emotion]["positive"]

        expanded_query = (
            feeling.strip().lower()
            + ". "
            + ", ".join(themes)
        )

        return expanded_query

    # ============================================================
    # SEMANTIC SEARCH
    # ============================================================

    def search(self, feeling, limit=30):

        feeling = feeling.strip()

        expanded_query = self.build_search_query(
            feeling
        )

        print(
            "\\nSEARCH QUERY:",
            expanded_query
        )

        # Local BM25 retrieval: no hosted embedding API required.
        # Read the existing Scripture corpus from ChromaDB and
        # rank verses using query-term relevance.
        results = self.collection.get(
            include=[
                "documents",
                "metadatas",
            ]
        )

        documents = results.get("documents") or []
        metadatas = results.get("metadatas") or []

        if not documents:
            return []

        stop_words = {
            "a", "an", "and", "are", "as", "at", "be", "been",
            "but", "by", "for", "from", "had", "has", "have",
            "he", "her", "his", "i", "in", "is", "it", "its",
            "me", "my", "of", "on", "or", "our", "she", "that",
            "the", "their", "them", "there", "these", "they",
            "this", "to", "us", "was", "we", "were", "what",
            "when", "where", "which", "who", "why", "will",
            "with", "you", "your",
        }

        query_tokens = [
            token
            for token in re.findall(r"[a-z0-9']+", expanded_query.lower())
            if len(token) > 1 and token not in stop_words
        ]

        if not query_tokens:
            query_tokens = [
                token
                for token in re.findall(r"[a-z0-9']+", feeling.lower())
                if len(token) > 1
            ]

        if not query_tokens:
            return []

        query_terms = set(query_tokens)
        tokenized_documents = []
        document_frequency = Counter()
        total_length = 0

        for document in documents:
            tokens = re.findall(r"[a-z0-9']+", (document or "").lower())
            frequencies = Counter(tokens)
            tokenized_documents.append((frequencies, len(tokens)))
            total_length += len(tokens)

            for term in query_terms:
                if frequencies.get(term, 0) > 0:
                    document_frequency[term] += 1

        total_documents = len(documents)
        average_length = total_length / max(total_documents, 1)
        ranked = []

        # BM25 parameters.
        k1 = 1.5
        b = 0.75

        for index, (frequencies, document_length) in enumerate(
            tokenized_documents
        ):
            score = 0.0

            for term in query_terms:
                term_frequency = frequencies.get(term, 0)

                if term_frequency == 0:
                    continue

                df = document_frequency[term]
                inverse_document_frequency = math.log(
                    1 + (
                        total_documents - df + 0.5
                    ) / (df + 0.5)
                )

                denominator = term_frequency + k1 * (
                    1 - b + b * document_length / max(average_length, 1)
                )

                score += inverse_document_frequency * (
                    term_frequency * (k1 + 1)
                ) / denominator

            if score > 0:
                metadata = metadatas[index]
                ranked.append({
                    "book": metadata["book"],
                    "chapter": metadata["chapter"],
                    "verse": metadata["verse"],
                    "text": documents[index],
                    # Preserve the distance field expected by the
                    # existing candidate-scoring function.
                    "distance": 1.0 / (1.0 + score),
                })

        ranked.sort(
            key=lambda verse: verse["distance"]
        )

        return ranked[:limit]


    # ============================================================
    # SCORE CANDIDATES
    # ============================================================

    def score_candidate(self, verse, feeling):

        emotion = self.detect_emotion(feeling)

        text = verse["text"].lower()

        score = 0

        # --------------------------------------------------------
        # Semantic similarity
        # --------------------------------------------------------

        distance = verse.get("distance", 1)

        # Smaller distance = better similarity.
        similarity_score = max(
            0,
            10 - (distance * 10)
        )

        score += similarity_score

        # --------------------------------------------------------
        # Emotional category scoring
        # --------------------------------------------------------

        if emotion:

            rules = self.EMOTION_THEMES[emotion]

            for phrase in rules["positive"]:

                if phrase.lower() in text:
                    score += 8

            for phrase in rules["negative"]:

                if phrase.lower() in text:
                    score -= 10

        # --------------------------------------------------------
        # General negative content
        # --------------------------------------------------------

        for phrase in self.GENERAL_NEGATIVE_PATTERNS:

            if phrase.lower() in text:
                score -= 5

        # --------------------------------------------------------
        # Constructive biblical language
        # --------------------------------------------------------

        constructive_words = [
            "comfort",
            "hope",
            "peace",
            "strength",
            "refuge",
            "wisdom",
            "understanding",
            "guide",
            "guidance",
            "joy",
            "grace",
            "mercy",
            "forgive",
            "forgiveness",
            "love",
            "faith",
            "trust",
            "help",
            "salvation",
            "rest",
        ]

        for word in constructive_words:

            if word in text:
                score += 2

        # --------------------------------------------------------
        # Explicit distress descriptions
        # --------------------------------------------------------

        distress_words = [
            "desolate",
            "faint",
            "crushed",
            "weary",
            "troubled",
            "sorrow",
            "mourning",
            "weeping",
            "terror",
            "horror",
            "despair",
        ]

        for word in distress_words:

            if word in text:
                score -= 3

        return score

    # ============================================================
    # RANK CANDIDATES
    # ============================================================

    def rank_candidates(self, feeling, verses):

        scored = []

        for verse in verses:

            score = self.score_candidate(
                verse,
                feeling
            )

            verse_copy = verse.copy()

            verse_copy["score"] = score

            scored.append(verse_copy)

        scored.sort(
            key=lambda x: x["score"],
            reverse=True
        )

        print("\nRANKED CANDIDATES:")

        for index, verse in enumerate(
            scored[:10],
            start=1
        ):

            print(
                f"{index}. "
                f"{verse['book']} "
                f"{verse['chapter']}:{verse['verse']} "
                f"| score={verse['score']:.2f} "
                f"| {verse['text']}"
            )

        return scored

    # ============================================================
    # SELECT BEST VERSE
    # ============================================================

    def select_best_verse(
        self,
        feeling,
        verses
    ):

        if not verses:
            return None

        # --------------------------------------------------------
        # Rank candidates
        # --------------------------------------------------------

        ranked = self.rank_candidates(
            feeling,
            verses
        )

        # --------------------------------------------------------
        # Only give the strongest candidates to Groq.
        # --------------------------------------------------------

        top_candidates = ranked[:10]

        # --------------------------------------------------------
        # Build selection prompt
        # --------------------------------------------------------

        prompt = f"""
You are selecting one Bible verse for the Bible Answers application.

User feeling:

{feeling}

Select the ONE candidate that best responds constructively
to the user's emotional need.

IMPORTANT:

A verse that merely DESCRIBES the negative emotion is not preferred.

Prefer a verse that RESPONDS to the emotion with:

- hope
- comfort
- peace
- courage
- strength
- wisdom
- guidance
- God's presence
- reassurance
- forgiveness
- grace
- joy

Examples:

Fear → courage, God's presence, protection, reassurance.

Loneliness → God's presence, companionship, comfort, belonging.

Confusion → wisdom, understanding, guidance, clarity.

Overwhelmed → strength, refuge, peace, rest, God's help.

Shame → forgiveness, grace, mercy, restoration.

Lost → guidance, direction, God's presence.

Sadness → comfort, hope, peace, joy.

Do not choose a verse merely because it contains the
same emotional word as the user.

Do not invent meaning.

Choose exactly ONE candidate.

Return ONLY its number.

No explanation.
No punctuation.
No Bible reference.

CANDIDATES:

"""

        for index, verse in enumerate(
            top_candidates,
            start=1
        ):

            prompt += (
                f"{index}. "
                f"{verse['book']} "
                f"{verse['chapter']}:{verse['verse']} - "
                f"{verse['text']}\n"
            )

        # --------------------------------------------------------
        # Ask Groq
        # --------------------------------------------------------

        selection = self.llm.generate(
            prompt
        )

        print(
            "\nLLM VERSE SELECTION:",
            selection
        )

        # --------------------------------------------------------
        # Extract first integer.
        # --------------------------------------------------------

        match = re.search(
            r"\b(\d+)\b",
            selection
        )

        if not match:

            selected_number = 1

        else:

            selected_number = int(
                match.group(1)
            )

        # --------------------------------------------------------
        # Validate selection.
        # --------------------------------------------------------

        if (
            selected_number < 1
            or selected_number > len(top_candidates)
        ):

            selected_number = 1

        selected = top_candidates[
            selected_number - 1
        ]

        print(
            "\nFINAL VERSE:",
            selected["book"],
            selected["chapter"],
            selected["verse"]
        )

        print(
            "FINAL SCORE:",
            selected["score"]
        )

        return selected

    # ============================================================
    # GET BIBLE CHAPTER
    # ============================================================

    def get_chapter(self, book, chapter):
        """
        Retrieve every verse from a specific Bible chapter.
        """

        results = self.collection.get(
            where={
                "$and": [
                    {"book": book},
                    {"chapter": chapter}
                ]
            },
            include=[
                "documents",
                "metadatas"
            ]
        )

        verses = []

        for document, metadata in zip(
            results["documents"],
            results["metadatas"]
        ):

            verses.append({
                "book": metadata["book"],
                "chapter": metadata["chapter"],
                "verse": metadata["verse"],
                "text": document
            })

        verses.sort(
            key=lambda verse: verse["verse"]
        )

        return verses