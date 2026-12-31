// Topic pages (/topics/<slug>/): one question people search for, and the papers that disagree on it. The words under "Our
// summary" are ours, written with AI from the abstracts and records named here. Quotes are the papers' own words, exactly as
// in the stored abstracts (backend/tests/api/test_topics.py checks every one). Titles, years, links and each record's
// status are read from the data when the site is built, never typed here.
export interface TopicPaper { wid: string; quote: string }
export interface TopicSide { says: string; papers: TopicPaper[] }
export interface Topic {
  slug: string; library: string; question: string;
  /** the short answer, also the page's search snippet */
  answer: string;
  sides: [TopicSide, TopicSide];
  differ: string[]; unknown: string[];
  /** the question records behind the page */
  records: string[];
}

export const TOPICS: Topic[] = [
  {
    slug: "ultra-processed-food-heart-disease", library: "ultra-processed-foods-health",
    question: "Is ultra-processed food linked to heart disease deaths?",
    answer: "Studies disagree. Two reviews and a US study of 91,891 people link high intake to about 50% more cardiovascular deaths. Two long US studies of health workers found no such link. All of them watched people’s diets rather than changing them, so none shows cause.",
    sides: [
      { says: "High intake goes with more cardiovascular deaths", papers: [
        { wid: "W4206793787", quote: "Our results showed that UPF consumption was related to an enhanced risk of all-cause mortality (HR = 1.21; 95% CI: 1.13, 1.30; I2 = 21.9%; p < 0.001), cardiovascular diseases (CVDs)-cause mortality (HR = 1.50; 95% CI: 1.37, 1.63; I2 = 0.0%; p < 0.001)" },
        { wid: "W4392600894", quote: "convincing evidence (class I) supported direct associations between greater ultra-processed food exposure and higher risks of incident cardiovascular disease related mortality (risk ratio 1.50, 95% confidence interval 1.37 to 1.63; GRADE=very low)" },
        { wid: "W3124608917", quote: "High consumption of ultra-processed foods is associated with increased risks of overall cardiovascular and heart disease mortality." }] },
      { says: "No link with cardiovascular deaths", papers: [
        { wid: "W4396779463", quote: "No associations were found for cancer or cardiovascular mortality." }] },
    ],
    differ: [
      "Different people. The study that found no link followed nurses and male health professionals. The 91,891-person study used people from a cancer screening trial.",
      "Different comparisons. One compares the highest and lowest fifth of eaters, the other the highest and lowest quarter.",
      "Diet as a whole. In the study with no link, overall diet quality mattered: among people with similar diet quality, ultra-processed food showed no consistent link with deaths.",
      "The two reviews may not be separate evidence. They report the same figure (1.50, 1.37 to 1.63), and one of them rates its quality as very low.",
    ],
    unknown: [
      "Whether the processing itself matters, or what else people who eat more of it have in common.",
      "Which foods matter most. In the study with no overall link to heart deaths, ready-to-eat meat, poultry and seafood products still went with more deaths from all causes.",
      "What a trial that changed people’s diets for years would show.",
    ],
    records: ["Q7LJ63UJ", "QX65IGGZ", "QHHTH2IP", "QOKO6WAG"],
  },
  {
    slug: "moderate-drinking-live-longer", library: "moderate-drinking-health",
    question: "Do moderate drinkers live longer?",
    answer: "Studies disagree, and much depends on who counts as a non-drinker. Several found the lowest death rates in light and moderate drinkers. Two large reviews that corrected for people who had stopped drinking found no significant benefit.",
    sides: [
      { says: "Light and moderate drinkers had lower death rates", papers: [
        { wid: "W2004808523", quote: "Persons with stable patterns of light and moderate alcohol intake had the lowest all-cause mortality." },
        { wid: "W2109129984", quote: "Secondary analysis of mortality from all causes showed lower risk for drinkers compared with non-drinkers (relative risk 0.87 (0.83 to 0.92))." },
        { wid: "W2123684499", quote: "Men who consumed 1-20 g alcohol/day had a significantly lower all-cause and cardiovascular mortality." }] },
      { says: "No clear benefit", papers: [
        { wid: "W4362475462", quote: "daily low or moderate alcohol intake was not significantly associated with all-cause mortality risk, while increased risk was evident at higher consumption levels, starting at lower levels for women than men" },
        { wid: "W2311763102", quote: "low-volume alcohol consumption has no net mortality benefit compared with lifetime abstention or occasional drinking" },
        { wid: "W2145664345", quote: "there is no convincing evidence that light or moderate drinking has a protective effect on total or cardiovascular mortality in these middle-aged British men" }] },
    ],
    differ: [
      "Who the non-drinkers are. Some people stop drinking because they are ill. If they are counted as non-drinkers, drinkers look healthier than they are.",
      "The correction changes the answer. In the 2016 review, low-volume drinkers had a relative risk of 0.86 before adjusting for this and for study quality, and 0.97, no longer significant, after it.",
      "Different groups of people: a general population sample, German men, and middle-aged British men.",
    ],
    unknown: [
      "Whether any benefit is left once every bias is dealt with. None of the papers quoted here is a trial that assigned people to drink or not.",
      "How the answer changes with sex and age. The 2023 review found risk rising at lower amounts for women than for men.",
    ],
    records: ["QKTPWYOQ", "QUU5YDZB", "QZG5Z6DP"],
  },
  {
    slug: "moderate-drinking-colorectal-cancer", library: "moderate-drinking-health",
    question: "Does moderate drinking raise the risk of colorectal cancer?",
    answer: "A study of 23 million Koreans and a review of 139 studies say yes, even for light drinking. A small Greek study found the opposite for moderate drinkers. It compared 250 patients with 250 other people and asked about past drinking.",
    sides: [
      { says: "Higher risk, even with light drinking", papers: [
        { wid: "W2764196955", quote: "Light drinking including even one alcoholic drink a day is associated with increased risks of esophageal, gastric and colorectal cancer." },
        { wid: "W4387972962", quote: "Light alcohol consumption was significantly associated with higher risks of esophageal, colorectal, and breast cancers." }] },
      { says: "Lower odds in moderate drinkers", papers: [
        { wid: "W2312990902", quote: "moderate alcohol intake (12-35 g/day) was associated with a significantly decreased likelihood of colorectal cancer in men (OR, 0.35; 95% CI, 0.16-0.74) and in women (OR, 0.40; 95% CI, 0.18-0.91)" }] },
    ],
    differ: [
      "How the studies were done. The Greek study asked people who already had cancer, and people who did not, what they drank in the past year, which leaves room for faulty memory. The Korean study recorded drinking in 23 million adults and then followed them.",
      "What drinkers were compared with. The Greek study compared them with people drinking under 12 g a day; the Korean study with non-drinkers.",
      "The groups in the Greek study differed in age: 63 on average for patients, 55 for the others.",
    ],
    unknown: [
      "Whether the type of drink matters. In the Greek study, red wine went with lower odds, clearly in men but not in women.",
      "What happens over a longer time. The Korean study followed people for a median of 5.4 years, and cancers can take longer to appear.",
    ],
    records: ["QGJA62OO", "QZQNIE27"],
  },
  {
    slug: "saturated-fat-heart-disease", library: "diet-and-mortality",
    question: "Does saturated fat cause heart disease?",
    answer: "Studies disagree. Two US studies link higher intake to more heart disease; a review of similar studies found no link. On swapping it for vegetable oil, the American Heart Association reports about 30% less cardiovascular disease in trials, while a re-analysis of trials found no benefit on deaths.",
    sides: [
      { says: "More saturated fat goes with more heart disease, or replacing it helps", papers: [
        { wid: "W2553787900", quote: "Higher dietary intakes of major SFAs are associated with an increased risk of coronary heart disease." },
        { wid: "W2625336870", quote: "randomized controlled trials that lowered intake of dietary saturated fat and replaced it with polyunsaturated vegetable oil reduced CVD by ≈30%, similar to the reduction achieved by statin treatment" }] },
      { says: "No link, or no benefit from replacing it", papers: [
        { wid: "W2151604950", quote: "Saturated fats are not associated with all cause mortality, CVD, CHD, ischemic stroke, or type 2 diabetes, but the evidence is heterogeneous with methodological limitations." },
        { wid: "W2340016801", quote: "these cholesterol lowering interventions showed no evidence of benefit on mortality from coronary heart disease (1.13, 0.83 to 1.54) or all cause mortality (1.07, 0.90 to 1.27)" }] },
    ],
    differ: [
      "What people eat instead. The American Heart Association paper says replacing saturated fat with refined carbohydrates and sugars did not lower cardiovascular disease, while replacing it with polyunsaturated oil did.",
      "What was counted. The re-analysis looks at deaths; the American Heart Association figure is for cardiovascular disease.",
      "The numbers are closer than the conclusions. The review’s estimate for heart disease (1.06, range 0.95 to 1.17) overlaps with the two US studies’ (1.18, range 1.09 to 1.28).",
    ],
    unknown: [
      "Which older trials should count. The Minnesota data were recovered decades after the trial ended, and its authors say unpublished results have made the benefit look larger than it is.",
      "How sure anyone can be from diet studies that only watch people. The review rated the certainty of its saturated-fat results as very low.",
    ],
    records: ["QB7MKWLZ", "Q72467Z3"],
  },
  {
    slug: "is-ego-depletion-real", library: "ego-depletion",
    question: "Is ego depletion real?",
    answer: "If it is, it looks much smaller than reported in 2010. A review of 83 studies that year found a clear effect. Later work that corrected for unpublished results, or ran the same test in many labs, found a very small effect or none.",
    sides: [
      { says: "There is an effect", papers: [
        { wid: "W2060763381", quote: "Results revealed a significant effect of ego depletion on self-control task performance." },
        { wid: "W3014898655", quote: "Data from 12 labs across the globe (N = 1,775) revealed a small and significant ego depletion effect, d = 0.10." }] },
      { says: "Little or no effect", papers: [
        { wid: "W2186516452", quote: "We find very little evidence that the depletion effect is a real phenomenon, at least when assessed with the methods most frequently used in the laboratory." },
        { wid: "W2007393966", quote: "we found very strong signals of publication bias, along with an indication that the depletion effect is actually no different from zero" },
        { wid: "W3119325546", quote: "Hence, preregistered analyses did not find evidence for a depletion effect." },
        { wid: "W2274591123", quote: "participants in the depletion condition did not perform worse than control participants on the subsequent self-control task" }] },
    ],
    differ: [
      "Unpublished results. Studies that find nothing are published less often. The 2014 paper re-analysed the 2010 review’s own data (average effect d = 0.62) and, after correcting for this, could not tell the effect from zero.",
      "Plans fixed in advance. The two many-lab tests set out their analyses beforehand. They found effects of 0.10, which was statistically significant, and 0.06, which was not.",
      "Different tasks. The many-lab tests used different ways of tiring people’s self-control and of measuring it afterwards.",
    ],
    unknown: [
      "Whether stronger or longer tasks than those used in laboratories have a larger effect.",
      "Whether it depends on how tired people feel. The 36-lab test saw a larger effect in people who reported more fatigue, but that was an exploratory result.",
    ],
    records: ["QZ6XTO7L", "QGESHM3J", "QPER2RSX", "Q4QNZ3VV"],
  },
  {
    slug: "is-willpower-a-limited-resource", library: "ego-depletion",
    question: "Is willpower a limited resource?",
    answer: "Papers disagree. Work from 2002 to 2007 says self-control draws on a limited supply, perhaps blood glucose. Later papers argue that the brain has enough fuel and chooses how to spend it, that people’s beliefs about willpower matter, or that the evidence for a limit is weak.",
    sides: [
      { says: "Self-control uses up a limited supply", papers: [
        { wid: "W3124686", quote: "A program of laboratory studies suggests that self-control depends on a limited resource, akin to energy or strength." },
        { wid: "W2146569853", quote: "A single act of self-control causes glucose to drop below optimal levels, thereby impairing subsequent attempts at self-control." },
        { wid: "W2108897328", quote: "The exertion of self-control appears to depend on a limited resource." }] },
      { says: "The limit is not a supply that runs out", papers: [
        { wid: "W2152858830", quote: "the brain has both sufficient resources and resource delivery mechanisms with which to support self-control but that these resources are allocated in accordance with personal priorities" },
        { wid: "W2118108696", quote: "People who viewed the capacity for self-control as not limited did not show diminished self-control after a depleting experience." },
        { wid: "W2186516452", quote: "Our results strongly challenge the idea that self-control functions as if it relies on a limited psychological or physical resource." }] },
    ],
    differ: [
      "Different kinds of paper. The 2007 glucose paper reports experiments. The 2011 reply is an argument from evolution and physiology, with new predictions to test.",
      "The same drop can be explained in two ways: people run out, or people decide to spend less effort.",
      "The basic effect is itself disputed. If tiring self-control barely lowers later performance, there is less for a limited supply to explain.",
    ],
    unknown: [
      "Whether beliefs about willpower matter. The 2010 studies found that they do; a 36-lab test in 2021 found that they did not change the effect.",
      "What a supply would physically be. Glucose is one suggestion, and it is disputed.",
    ],
    records: ["QJA63EJ5", "QNJTRP42", "QJ3QIDOM", "QS3UCEIJ", "Q4QNZ3VV"],
  },
  {
    slug: "does-growth-mindset-work", library: "growth-mindset",
    question: "Does growth mindset work?",
    answer: "For school grades, the more careful evidence here says very little. A 2025 review of 24 randomised trials found that the strongest ones show no effect or a very small one. Papers reporting a clear benefit rest on looser kinds of evidence.",
    sides: [
      { says: "It raises achievement", papers: [
        { wid: "W4392863705", quote: "provide evidence of the positive impact of growth mindset interventions on students' academic achievement, motivation, engagement, resilience, and persistence" },
        { wid: "W2322168695", quote: "the powerful impact of growth mindset messages upon students' attainment" }] },
      { says: "Little or no effect on achievement", papers: [
        { wid: "W4410037146", quote: "growth mindset interventions targeted for school‐age students, do not have much or any relevant impact in academic achievement" }] },
    ],
    differ: [
      "The kind of evidence. The 2025 review counts randomised trials that measured school performance. The 2024 paper is a qualitative review of documents, and the 2013 paper is an article about teaching practice.",
      "The strength of the trials. In the 2025 review, the larger trials with little missing data show effects between −0.01 and +0.065.",
      "Who ran the studies. The 2025 review raises a possible conflict of interest in some of them, and says some null results may never have been published.",
    ],
    unknown: [
      "Whether some students gain more than others.",
      "Whether motivation or persistence changes even where grades do not. The 2025 review looked at school performance.",
    ],
    records: ["QJ7YKC5O", "QTTZYXOD"],
  },
  {
    slug: "social-media-teen-mental-health", library: "social-media-teen-mental-health",
    question: "Does social media cause mental health problems in teens?",
    answer: "It has not been shown here either way. Two recent reviews disagree on whether social media use and poor mental health even go together: one of 46 studies says the claims of harm are not supported, one of 12 finds a clear link. A link would still not show which causes which.",
    sides: [
      { says: "Use goes with worse mental health", papers: [
        { wid: "W7225428345", quote: "Social media use was significantly associated with worse mental health (r = 0.308, 95%CI: 0.239–0.374, p < 0.001) with high heterogeneity" }] },
      { says: "The evidence does not support claims of harm", papers: [
        { wid: "W4403099543", quote: "Results indicated that the current pool of research is unable to support claims of harmful effects for social media use on youth internalizing disorders." }] },
    ],
    differ: [
      "Different studies went in: 46 in one review, 12 in the other.",
      "Different outcomes. The review of 46 looks at problems such as anxiety and depression; the review of 12 at mental health more widely.",
      "Different ages. The review of 12 found the strongest link in primary school pupils and the weakest in middle school, so the mix of ages can move the average.",
      "The studies inside the smaller review vary a great deal, which makes any single average less certain.",
    ],
    unknown: [
      "Which way it runs: whether use harms mental health, whether young people who feel worse use it more, or both.",
      "What kind of use matters. An average over all use can hide both harm and benefit.",
    ],
    records: ["QZXX5YSU"],
  },
  {
    slug: "screen-time-anxiety-teens", library: "social-media-teen-mental-health",
    question: "Does screen time cause anxiety in teens?",
    answer: "Studies disagree, and none here shows cause. In 17,174 Canadian students, more screen time went with more anxiety a year later. In 4,058 Australian teenagers it did not. Studies of well-being are split in the same way.",
    sides: [
      { says: "More screen time goes with more symptoms or lower well-being", papers: [
        { wid: "W4367180642", quote: "Higher screen time was longitudinally associated with higher anxiety and depression symptoms at one-year follow-up in adolescents." },
        { wid: "W2896921383", quote: "After 1 h/day of use, more hours of daily screen time were associated with lower psychological well-being" },
        { wid: "W2611804237", quote: "daily reports of both time spent using digital technologies and the number of text messages sent were associated with increased same-day attention deficit hyperactivity disorder (ADHD) and conduct disorder (CD) symptoms" }] },
      { says: "Little or no link", papers: [
        { wid: "W4409709971", quote: "Each additional hour of screen time corresponded with only a .15 increase in depression at 12 months and showed no association with anxiety at 12 months." },
        { wid: "W2934563845", quote: "We found little evidence for substantial negative associations between digital-screen engagement" },
        { wid: "W2969848594", quote: "Adolescents' reported mental health was also not worse on days when they reported spending more versus less time on technology." }] },
    ],
    differ: [
      "Same moment or a year later. In the Australian study, screen time and anxiety went together when measured at the same time, and not a year later.",
      "How screen time was measured. The study of three countries used time diaries, and its authors say the usual self-reports are inaccurate. The Canadian study used self-reports.",
      "Who took part. The study that found more symptoms on heavier days followed 151 teenagers already at risk.",
    ],
    unknown: [
      "Which comes before the other. The Australian authors suggest it may run both ways, and ask for experiments.",
      "Whether the kind of screen use matters. In the Canadian study the strength of the link varied with it.",
    ],
    records: ["QJDK52SA", "QQLCY23K", "QWGJ45NT"],
  },
  {
    slug: "is-stereotype-threat-real", library: "stereotype-threat",
    question: "Is stereotype threat real?",
    answer: "Studies disagree. Some experiments find that reminders of a stereotype lower girls’ or women’s maths scores. Three studies with 931 school students found no such effect in girls, and a 2018 paper found none in women. Researchers also disagree on how it would work.",
    sides: [
      { says: "Reminders of a stereotype lower performance", papers: [
        { wid: "W1979858110", quote: "It also provided initial evidence for a decrement in 10-year-old girls' mathematics performance when stereotype threat was made salient" },
        { wid: "W1979594809", quote: "a reduction in working memory capacity mediates the effect of stereotype threat on women's math performance" },
        { wid: "W2157313958", quote: "In the low and control power conditions, women showed reduced working memory capacity in response to stereotype threat, accounting for threat's effect on performance." }] },
      { says: "No effect found, or a different explanation", papers: [
        { wid: "W2113118428", quote: "Across studies, we found no evidence that the mathematics performance of school-age girls was impacted by stereotype threat." },
        { wid: "W2889641004", quote: "stereotype threat did not significantly impair women's inhibitory control (Experiments 1 and 2) or mathematical performance (Experiment 2)" },
        { wid: "W2095838314", quote: "Results from 4 experiments support the mere effort but not the working memory interference account." }] },
    ],
    differ: [
      "Age. Two of these papers study school pupils; the others study women.",
      "How the stereotype was brought to mind. The 931-student work tried three ways, from subtle to direct, and found no effect with any of them.",
      "Unpublished results. The authors of the 931-student work say that studies in children which found nothing may be missing from the record.",
    ],
    unknown: [
      "Whether the effect appears in very specific situations and not in others, which is one of the explanations the 931-student paper gives for finding nothing.",
      "How it would work. One account says worry takes up working memory; another says people try harder in a way that gets in the way.",
    ],
    records: ["Q74W5Q2Y", "QARXTV62", "QBQQLHJG", "QR7QRRB4"],
  },
];

export const topicsOfRecord = (qid: string): Topic[] => TOPICS.filter((t) => t.records.includes(qid));
