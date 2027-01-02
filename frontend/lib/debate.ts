// The questions /debate/ offers, chosen by hand: each has two sides that answer each other, with at least two papers quoted
// on both (backend/tests/api/test_debate.py). Every word about a question comes from its topic page (lib/topics.ts).
import { TOPICS, type Topic, type TopicSide } from "./topics";

const SLUGS = ["do-vegetarians-live-longer", "working-from-home-productivity", "screen-time-anxiety-teens", "crime-prediction-algorithm-bias",
  "does-growth-mindset-work", "saturated-fat-heart-disease", "is-willpower-a-limited-resource", "salt-heart-disease", "social-media-teen-sleep",
  "red-meat-heart-disease", "working-from-home-happiness", "ultra-processed-food-heart-disease"];

export const DEBATES: Array<{ topic: Topic; sides: [TopicSide, TopicSide] }> = SLUGS.map((slug) => {
  const topic = TOPICS.find((t) => t.slug === slug)!;
  return { topic, sides: [topic.sides[0], topic.sides[1]] };
});
