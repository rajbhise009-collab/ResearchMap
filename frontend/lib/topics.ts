// Topic pages (/topics/<slug>/): one question people search for, and what the papers in the library found on it. The words
// under "Our summary" are ours, written with AI from the papers named here (their abstracts, and the full text where we hold
// it). Quotes are the papers' own words, exactly as in the stored abstracts (backend/tests/api/test_topics.py checks every
// one). Titles, years, links and each record's status are read from the data when the site is built, never typed here.
export interface TopicPaper { wid: string; quote: string }
export interface TopicSide { says: string; papers: TopicPaper[] }
/** A figure with its source beside it. `value` is copied from the paper's stored abstract, character for character. */
export interface TopicNumber { wid: string; value: string; what: string }
export interface Topic {
  slug: string; library: string; question: string;
  /** 40 to 60 words that make sense on their own; its opening sentences are the page's search snippet */
  answer: string;
  numbers: TopicNumber[];
  /** up to three related questions, answered from the evidence on the page and nothing else */
  asked: Array<{ q: string; a: string }>;
  /** four questions for a class, on the class sheet (/topics/<slug>/class-sheet/); they ask, and state nothing new */
  discuss: [string, string, string, string];
  /** YYYY-MM-DD: when the page came out, and when its words last changed. Typed by hand, never the build date. */
  published: string; updated: string;
  /** at least two groups of papers; the quoted papers may come from anywhere in the page's library */
  sides: TopicSide[];
  differ: string[]; unknown: string[];
  /** the question records behind the page */
  records: string[];
}

export const TOPICS: Topic[] = [
  {
    slug: "ultra-processed-food-heart-disease", library: "ultra-processed-foods-health",
    question: "Is ultra-processed food linked to heart disease deaths?",
    answer: "Many studies link ultra-processed food to more deaths from heart and blood-vessel disease, but not all do. A 2021 review put such deaths 50% higher in people who eat the most. A study of 114,064 US health workers found no link. All of these studies just observed people, so they cannot show that the food is the cause.",
    published: "2026-12-31", updated: "2027-01-01",
    numbers: [
      { wid: "W4206793787", value: "HR = 1.50", what: "Cardiovascular deaths in people who eat the most, against those who eat the least: 50% higher. One US study seems to drive this figure." },
      { wid: "W4206793787", value: "HR = 1.66", what: "Deaths from heart disease alone: 66% higher, from just two studies." },
      { wid: "W4399654140", value: "126,842", what: "People in a UK study, followed for about nine years, that linked ultra-processed food to higher cardiovascular risk and deaths." },
      { wid: "W4396779463", value: "74 563 women and 39 501 men", what: "US health workers followed for about three decades. No link with cardiovascular deaths was found." },
    ],
    asked: [
      { q: "Is ultra-processed food proven to cause heart disease?", a: "No. The studies behind this page observed people and did not change their diets. People who eat a lot of this food may differ in other ways, such as the quality of their whole diet. None of the papers here is a trial that changed people’s diets for years." },
      { q: "Which ultra-processed foods show the strongest link?", a: "Processed meat stands out in two papers on overlapping groups of US health workers. One linked ready-to-eat meat, poultry and seafood products with deaths. The other linked processed meat and sweetened drinks with more cardiovascular disease, but breads and cereals, yoghurt and dairy desserts, and savoury snacks with less." },
      { q: "Is there a safe amount?", a: "No safe amount has been shown. One US study saw no clear link with cardiovascular deaths below about 2.4 servings a day, but a 2021 review found that risk rose steadily with intake. A 2024 review found about 5% more risk of cardiovascular death for each extra 50 g a day." },
    ],
    discuss: [
      "The studies on both sides watched what people ate and what happened later. What can a study like that show, and what can it not show?",
      "Some of the papers reuse the same studies. Why does that matter when you count how many papers are on each side?",
      "People who eat a lot of ultra-processed food may differ from others in other ways. Which differences would you want to measure, and why?",
      "Design a study that could show whether the processing itself matters. What would make it hard to run?",
    ],
    sides: [
      { says: "High intake goes with more cardiovascular deaths or disease", papers: [
        { wid: "W4392600894", quote: "convincing evidence (class I) supported direct associations between greater ultra-processed food exposure and higher risks of incident cardiovascular disease related mortality (risk ratio 1.50, 95% confidence interval 1.37 to 1.63; GRADE=very low)" },
        { wid: "W4391883887", quote: "Moderate certainty of evidence was found for all-cause mortality (Summary Risk Ratio per 50 g: 1.02; 95% confidence Interval (CI): 1.01, 1.03), cardiovascular disease incidence and mortality (per 50 g/d: 1.04; 95% CI: 1.02, 1.06, and 1.05; 95% CI: 1.01, 1.08)" },
        { wid: "W4206793787", quote: "Our results showed that UPF consumption was related to an enhanced risk of all-cause mortality (HR = 1.21; 95% CI: 1.13, 1.30; I2 = 21.9%; p < 0.001), cardiovascular diseases (CVDs)-cause mortality (HR = 1.50; 95% CI: 1.37, 1.63; I2 = 0.0%; p < 0.001)" },
        { wid: "W4402126601", quote: "Meta-analysing 22 prospective studies showed that total UPF intake at the highest category (vs. lowest) was associated with 17% (11%-24%), 23% (12%-34%), and 9% (3%-15%) higher CVD, CHD, and stroke risk." },
        { wid: "W4399654140", quote: "The contribution of all UPF was linked to higher CVD risk and mortality" },
        { wid: "W4297687935", quote: "The hazard ratios were 1.19 (1.05 to 1.36; absolute risk difference 9.7%, 5.0% to 14.3%) and 1.27 (1.02 to 1.58; 5.0%, 1.2% to 8.8%), respectively, for all cause and cardiovascular mortality when the two extreme categories of ultra-processed food intake were compared." },
        { wid: "W3124608917", quote: "High consumption of ultra-processed foods is associated with increased risks of overall cardiovascular and heart disease mortality." }] },
      { says: "No link with cardiovascular deaths", papers: [
        { wid: "W4396779463", quote: "No associations were found for cancer or cardiovascular mortality." },
        { wid: "W2917808568", quote: "No association with CVD mortality was observed (P-trend=0·86)." }] },
    ],
    differ: [
      "These are not all separate findings. The study of 91,891 US adults (2021) is one of the four studies behind the 2021 review’s figure for cardiovascular deaths. The review’s range (1.37 to 1.63) is almost the same as that study’s own (1.36 to 1.64), so that one study seems to drive the result.",
      "Heart disease deaths alone. The 2021 review pooled just two studies for this figure. The study of 91,891 US adults is one of them, and had found a 68% higher risk (range 50% to 87%).",
      "Overlap with single studies. The 2019 US study, which found no link, is one of the four studies behind the 2021 review’s figure for cardiovascular deaths, and so is an earlier paper from the Italian study.",
      "Two reviews, partly one source. The 2024 umbrella review in the BMJ takes its figure for heart disease deaths from the 2021 review quoted above. Its 50% figure for cardiovascular deaths comes from another review, and we could not check which studies are in that one.",
      "The quality ratings differ. One 2024 umbrella review rates the evidence on cardiovascular deaths as very low quality. The other finds moderate certainty for a different measure: about 5% more risk for each 50 g eaten a day.",
      "Dying of a disease is not the same as getting it. In the health workers, the quarter who ate the most had 1.05 times the rate of cardiovascular deaths (range 0.99 to 1.11), which could be chance. A study of overlapping groups of US health workers did find 11% more cardiovascular disease in those who ate the most.",
      "Diet as a whole. Among health workers with similar diet quality, ultra-processed food showed no consistent link with deaths. The Italian study found the opposite: the link with deaths was not explained by the poor quality of the food.",
    ],
    unknown: [
      "Whether the processing itself matters, or whether eating a lot of this food is mainly a sign of a poor diet. One of the umbrella reviews says this is unclear.",
      "Which foods matter most. In the health workers, ready-to-eat meat, poultry and seafood products showed the strongest links with deaths.",
      "What a trial that changed people’s diets for years would show. None of the papers quoted here is one.",
    ],
    records: ["Q7LJ63UJ", "QX65IGGZ", "QOKO6WAG"],
  },
  {
    slug: "moderate-drinking-live-longer", library: "moderate-drinking-health",
    question: "Do moderate drinkers live longer?",
    answer: "Studies disagree on whether moderate drinkers live longer. Many find lower death rates than in people who do not drink. But a 2023 review of 107 studies, which corrected for unfair comparisons, found no significant benefit, and genetic evidence from men in China found no protection. Heavier drinking is linked to more deaths.",
    published: "2026-12-31", updated: "2027-01-01",
    numbers: [
      { wid: "W4379742257", value: "918,529", what: "US adults followed for about 12.7 years. Light and moderate drinkers died less often than people who had never drunk." },
      { wid: "W2311763102", value: "RR = 0.86", what: "Risk of death in low-volume drinkers before correcting for unfair comparisons: 14% lower." },
      { wid: "W2311763102", value: "RR = 0.97", what: "The same risk after correcting for who counts as a non-drinker and for study quality: no longer a significant difference." },
      { wid: "W4362475462", value: "4 838 825", what: "People in the 107 studies of the 2023 review. Low or moderate daily drinking was not significantly linked to the risk of death." },
    ],
    asked: [
      { q: "Why do drinkers look healthier than non-drinkers in some studies?", a: "Partly because of who counts as a non-drinker. Some people stop drinking because they are ill, and counting them as non-drinkers makes drinkers look healthier than they are. In the 2016 review, the apparent benefit was no longer significant after correcting for this and for study quality." },
      { q: "Is there a safe amount of alcohol?", a: "A 2018 worldwide study, which weighed illness and injury as well as deaths, put the amount that minimises health loss at zero. Studies of deaths alone are more mixed. None of the papers quoted here is a trial, so where harm begins is not known exactly." },
      { q: "Is the risk the same for men and women?", a: "Not in the 2023 review: it found that risk rose at lower amounts for women than for men. The genetic evidence from China comes from men, because few women in that study drank." },
    ],
    discuss: [
      "Why might a group of “non-drinkers” include people who are already ill? How could that change the result?",
      "One study asked people how much they drink, and also used genes linked to drinking. What problem is that meant to solve?",
      "Two studies can use similar people and still reach different answers. Which choices by the researchers could explain that?",
      "What would you need to see before you said that light drinking helps, harms or does nothing?",
    ],
    sides: [
      { says: "Lower death rates in drinkers, mostly light or moderate ones", papers: [
        { wid: "W4379742257", quote: "Compared with lifetime abstainers, current infrequent, light, or moderate drinkers were at a lower risk of mortality from all causes" },
        { wid: "W7241582280", quote: "Compared with low alcohol consumption, moderate alcohol consumption was associated with lower all-cause and cardiovascular mortality, whereas never drinking was associated with lower all-cause, cardiovascular, and cancer mortality." },
        { wid: "W2109129984", quote: "Secondary analysis of mortality from all causes showed lower risk for drinkers compared with non-drinkers (relative risk 0.87 (0.83 to 0.92))." },
        { wid: "W2149650579", quote: "Low levels of alcohol intake (1-2 drinks per day for women and 2-4 drinks per day for men) are inversely associated with total mortality in both men and women." },
        { wid: "W2004808523", quote: "Persons with stable patterns of light and moderate alcohol intake had the lowest all-cause mortality." }] },
      { says: "No clear benefit, or a risk that starts low", papers: [
        { wid: "W4362475462", quote: "daily low or moderate alcohol intake was not significantly associated with all-cause mortality risk, while increased risk was evident at higher consumption levels, starting at lower levels for women than men" },
        { wid: "W2311763102", quote: "low-volume alcohol consumption has no net mortality benefit compared with lifetime abstention or occasional drinking" },
        { wid: "W4388871514", quote: "There was no genetic evidence of protection from moderate drinking for all-cause and cause-specific mortality, including CVD." },
        { wid: "W2889517514", quote: "We found that the risk of all-cause mortality, and of cancers specifically, rises with increasing levels of consumption, and the level of consumption that minimises health loss is zero." },
        { wid: "W7125738478", quote: "These findings do not support a protective interpretation of low-level alcohol consumption" }] },
      { says: "Heavier drinking: more deaths", papers: [
        { wid: "W2171583333", quote: "HRs comparing extreme drinkers (≥30 g/day in women and ≥60 g/day in men) to moderate drinkers (0.1-4.9 g/day) were 1.27 (95% CI 1.13 to 1.43) in women and 1.53 (1.39 to 1.68) in men." },
        { wid: "W4379742257", quote: "heavy drinkers had a significantly higher risk of mortality from all causes, cancer, and accidents (unintentional injuries)" }] },
    ],
    differ: [
      "Who the non-drinkers are. Some people stop drinking because they are ill. If they are counted as non-drinkers, drinkers look healthier than they are. In the 2016 review, low-volume drinkers had a relative risk of 0.86 before correcting for this and for study quality, and 0.97, no longer significant, after it. The 2023 review is an update of that one, so the two are not separate evidence.",
      "Former drinkers may not be the whole explanation. The US study compared drinkers with people who had never drunk, and light and moderate drinkers still had lower death rates. But people who never drink may differ from drinkers in other ways.",
      "Which drinkers are compared. In the Swedish study of 81,598 people, both moderate drinkers and people who never drank had lower death rates than very light drinkers. In the Korean study of 1.1 million, light drinkers had higher death rates than occasional drinkers. The 2011 review’s figure of 0.87 is for all drinkers together, not moderate ones.",
      "What is added up. The 2018 worldwide study weighs illness and injury as well as deaths, which is a wider question than whether drinkers live longer.",
      "Other differences between people. The Chinese study looked at the same question in two ways. When it compared what people said they drank, moderate drinkers had the lowest death rates. When it used genes that affect how much men drink, the risk rose steadily with more alcohol.",
    ],
    unknown: [
      "Whether light drinking has any benefit of its own. None of the papers quoted here is a trial that assigned people to drink or not.",
      "Whether the genetic result holds outside China and in women, few of whom drank in that study.",
      "Where the risk starts to rise. The 2023 review found that it does so at lower amounts for women than for men.",
    ],
    records: ["QKTPWYOQ", "QUU5YDZB"],
  },
  {
    slug: "moderate-drinking-colorectal-cancer", library: "moderate-drinking-health",
    question: "Does moderate drinking raise the risk of colorectal cancer?",
    answer: "Heavy drinking is linked to more colorectal cancer. For light and moderate drinking, large studies disagree and the differences are small. A study of 23 million Koreans found a slightly higher risk, while an analysis pooling 16 studies found slightly lower odds at up to two drinks a day. None of these studies can prove cause.",
    published: "2026-12-31", updated: "2027-01-01",
    numbers: [
      { wid: "W2764196955", value: "23,323,730", what: "Korean adults followed for a median of 5.4 years. Even light drinking was linked to a higher risk of colorectal cancer." },
      { wid: "W2943631130", value: "0.92", what: "Odds ratio at up to two drinks a day, against people who drank very little or nothing: 8% lower odds." },
      { wid: "W2943631130", value: "1.25", what: "Odds ratio at more than three drinks a day: 25% higher odds." },
      { wid: "W4387972962", value: "139 cohort studies", what: "Studies in the 2023 review of several cancers; 106 were pooled. It linked light drinking to a higher risk of this cancer." },
    ],
    asked: [
      { q: "Does one drink a day raise the risk of bowel cancer?", a: "The large studies here do not agree. The Korean study links even one drink a day to a slightly higher risk. For mild to moderate drinking, it saw the rise in men and not in women. The analysis of 16 studies found slightly lower odds at up to two drinks a day. Both differences are small." },
      { q: "How much does heavy drinking raise it?", a: "In the analysis of 16 studies, more than three drinks a day went with 25% higher odds of colorectal cancer. Two to three drinks a day showed no clear difference." },
      { q: "Does the type of drink matter?", a: "It is not known. In one small Greek study, red wine went with lower odds, clearly in men but not in women. It asked 250 people who already had cancer about the past year, so memory may have affected the answers. A study of 1.28 million UK women found similar cancer trends in women who drank only wine and in other drinkers, though that was for cancers in general." },
    ],
    discuss: [
      "One study is very large and another is small with wide ranges. How should that change the weight you give each one?",
      "One kind of study starts with people who have cancer and looks back. Another follows people forward. What can go wrong in each?",
      "A 4% higher risk sounds small. What else would you need to know to judge what it means for one person?",
      "Which comparison group would you choose for a study of light drinking, and why?",
    ],
    sides: [
      { says: "Higher risk, even with light drinking", papers: [
        { wid: "W4387972962", quote: "Light alcohol consumption was significantly associated with higher risks of esophageal, colorectal, and breast cancers." },
        { wid: "W2764196955", quote: "Light drinking including even one alcoholic drink a day is associated with increased risks of esophageal, gastric and colorectal cancer." }] },
      { says: "Lower odds with light or moderate drinking, higher with heavy drinking", papers: [
        { wid: "W2943631130", quote: "light/moderate drinking (up to 2 drinks/day) was associated with a decreased risk of CRC (odds ratio [OR]: 0.92, 95% confidence interval [CI]: 0.88-0.98, p = 0.005), heavy drinking (2-3 drinks/day) was not significantly associated with CRC risk (OR: 1.11, 95% CI: 0.99-1.24, p = 0.08) and very heavy drinking (more than 3 drinks/day) was associated with a significant increased risk (OR: 1.25, 95% CI: 1.11-1.40, p < 0.001)" },
        { wid: "W4281260822", quote: "High alcohol consumption, and to a lower extent, also alcohol abstinence were associated with increased CRC risk." },
        { wid: "W2312990902", quote: "moderate alcohol intake (12-35 g/day) was associated with a significantly decreased likelihood of colorectal cancer in men (OR, 0.35; 95% CI, 0.16-0.74) and in women (OR, 0.40; 95% CI, 0.18-0.91). High alcohol intake (more than 48 g/day) was associated with an increased likelihood, which was significant in men (OR, 3.45; 95% CI, 1.35-8.83) but not in women (OR, 3.40; 95% CI, 0.50-22.92)." }] },
      { says: "Risk rises with the amount", papers: [
        { wid: "W4380562645", quote: "Moderate and heavy drinkers showed an increased risk of early-onset CRC compared with light drinkers (aHR, 1.09 [95% CI, 1.02 to 1.16] and aHR, 1.20 [95% CI, 1.11 to 1.29], respectively)." },
        { wid: "W2115500566", quote: "Increasing alcohol consumption was associated with increased risks of cancers of the oral cavity and pharynx (increase per 10 g/d = 29%, 95% CI = 14% to 45%, Ptrend < .001), esophagus (22%, 95% CI = 8% to 38%, Ptrend = .002), larynx (44%, 95% CI = 10% to 88%, Ptrend = .008), rectum (10%, 95% CI = 2% to 18%, Ptrend = .02)" }] },
    ],
    differ: [
      "The differences are small either way. The review of 139 studies found a 4% higher risk with light drinking. The 23-million study found a 12% higher risk with mild to moderate drinking. That rise was seen in men (18%) and not in women. The analysis of 16 studies found 8% lower odds at up to two drinks a day.",
      "What drinkers were compared with. The 23-million study used non-drinkers. The analysis of 16 studies used people who drank nothing or very little (up to 1 g a day). The Greek study used people who drank less than 12 g a day, and the study of Koreans under 50 used light drinkers.",
      "Who the non-drinkers are. As general background, non-drinkers can include people who gave up because of illness, which can make light drinking look safer than it is.",
      "How the studies were done. The 23-million study recorded what people drank and then followed them. The Greek study asked 250 people who already had cancer, and 250 who did not, about the past year, and its authors warn that memory may have affected the answers. Its patients were also older: 63 on average, against 55.",
      "Size. The Greek study is small and its ranges are wide, so it counts for much less here than the analysis of 16 studies, which covers 14,276 people with the cancer.",
      "Colon or rectum. For the 1.28 million UK women, the abstract reports a rise in rectal cancer and does not mention colon cancer.",
      "The two Korean studies both use the country’s national health insurance data, so they are not fully separate evidence.",
    ],
    unknown: [
      "Whether light drinking lowers, raises or does not change the risk of this cancer.",
      "Whether the link is as strong in women as in men.",
      "Whether the type of drink matters. In the Greek study, red wine went with lower odds, clearly in men but not in women.",
      "What happens over a longer time. The 23-million study followed people for a median of 5.4 years, and cancers in general can take longer than that to appear.",
    ],
    records: ["QGJA62OO", "QZQNIE27"],
  },
  {
    slug: "saturated-fat-heart-disease", library: "diet-and-mortality",
    question: "Does saturated fat cause heart disease?",
    answer: "Eating less saturated fat seems to lower the combined risk of heart and blood-vessel events: a Cochrane review of trials found 17% fewer. The effect on heart disease alone is less clear, because reviews of trials disagree, and the Cochrane review found little or no effect on deaths. What people eat instead may matter too.",
    published: "2026-12-31", updated: "2027-01-01",
    numbers: [
      { wid: "W1600958960", value: "17%", what: "Fewer cardiovascular events of all kinds with less saturated fat, in 12 trials with 53,758 people." },
      { wid: "W2097226936", value: "19%", what: "Fewer heart disease events when polyunsaturated fat replaced saturated fat, in eight trials with 13,614 people." },
      { wid: "W2340016801", value: "1.13", what: "Risk ratio for deaths from heart disease in the 2016 re-analysis, with a range from 0.83 to 1.54: no sign of a benefit." },
    ],
    asked: [
      { q: "Does cutting saturated fat help people live longer?", a: "The Cochrane review of trials found little or no effect on deaths. It did find fewer cardiovascular events of all kinds taken together." },
      { q: "Does it matter what replaces it?", a: "Papers disagree. The American Heart Association paper says that swapping it for polyunsaturated oil lowered cardiovascular disease, and that swapping it for refined carbohydrates and sugars did not. The Cochrane review found no significant difference between polyunsaturated fat and carbohydrate." },
      { q: "Why do reviews of trials disagree?", a: "They count different trials and different things. A trial in Minnesota is in the 2010 review and the 2016 re-analysis, and was left out by the Cochrane review and the American Heart Association. Some count all cardiovascular events, others heart disease alone." },
    ],
    discuss: [
      "Why does it matter what people eat instead of saturated fat?",
      "One review counts all heart and blood-vessel events together; another looks at deaths. How can both be right?",
      "Old unpublished trial results were found and added later. What does that say about relying on published results alone?",
      "If you could pay for one new trial on this question, who would take part and what would you measure?",
    ],
    sides: [
      { says: "Less saturated fat, or replacing it, goes with less disease", papers: [
        { wid: "W1600958960", quote: "reducing dietary saturated fat reduced the risk of combined cardiovascular events by 17% (risk ratio (RR) 0.83; 95% confidence interval (CI) 0.70 to 0.98, 12 trials, 53,758 participants of whom 8% had a cardiovascular event, I² = 67%, GRADE moderate-quality evidence)" },
        { wid: "W2097226936", quote: "These findings provide evidence that consuming PUFA in place of SFA reduces CHD events in RCTs." },
        { wid: "W2625336870", quote: "randomized controlled trials that lowered intake of dietary saturated fat and replaced it with polyunsaturated vegetable oil reduced CVD by ≈30%, similar to the reduction achieved by statin treatment" },
        { wid: "W2553787900", quote: "Higher dietary intakes of major SFAs are associated with an increased risk of coronary heart disease." }] },
      { says: "No clear link or benefit", papers: [
        { wid: "W2340016801", quote: "these cholesterol lowering interventions showed no evidence of benefit on mortality from coronary heart disease (1.13, 0.83 to 1.54) or all cause mortality (1.07, 0.90 to 1.27)" },
        { wid: "W2112728975", quote: "a dietary intervention that reduced total fat intake and increased intakes of vegetables, fruits, and grains did not significantly reduce the risk of CHD, stroke, or CVD in postmenopausal women" },
        { wid: "W2151604950", quote: "Saturated fats are not associated with all cause mortality, CVD, CHD, ischemic stroke, or type 2 diabetes, but the evidence is heterogeneous with methodological limitations." },
        { wid: "W3036732773", quote: "Most recent meta-analyses of randomized trials and observational studies found no beneficial effects of reducing SFA intake on cardiovascular disease (CVD) and total mortality, and instead found protective effects against stroke." }] },
    ],
    differ: [
      "What was counted. The Cochrane review’s 17% is for all cardiovascular events together. For deaths from heart disease and for non-fatal heart attacks it found little or no effect, and for heart disease events overall it called the evidence unclear.",
      "Heart disease alone. A 2010 review of eight trials found 19% fewer heart disease events when polyunsaturated fat replaced saturated fat, and 20% fewer deaths from heart disease. The 2016 re-analysis, with a different set of trials, looked at deaths from heart disease and found no clear drop.",
      "Which trials count. The 2016 re-analysis pooled five trials with 10,808 people, including one in Minnesota whose unpublished data were partly recovered decades later. The American Heart Association left Minnesota out of the four trials behind its 30%. The Cochrane review left it out too, because people were followed for about a year on average. The 2010 review included it.",
      "Trials in more than one review. Some trials appear in more than one of the reviews quoted here, so the reviews are not separate evidence. The 2006 trial of 48,835 women, which found no significant drop, is the largest trial inside the Cochrane review.",
      "What people eat instead. The American Heart Association paper says that swapping saturated fat for refined carbohydrates and sugars did not lower cardiovascular disease, while swapping it for polyunsaturated oil did. The Cochrane review found no significant difference between swapping it for polyunsaturated fat and swapping it for carbohydrate.",
      "How much the diet changed. In the 2006 trial of 48,835 women, saturated fat fell by only 2.9% of energy. The Cochrane review found that bigger cuts went with bigger benefits.",
      "What the 2020 review says about stroke. Its “protective effects against stroke” appears to be about saturated fat itself, not about cutting it. The 2015 review found no link with ischaemic stroke, the kind caused by a blocked blood vessel, and the Cochrane review called the effect of cutting saturated fat on stroke unclear.",
      "Studies that only watch what people eat are weaker evidence than trials, and they disagree less than it seems. One review’s estimate for heart disease (1.06, range 0.95 to 1.17) overlaps with the estimate from two US groups (1.18, range 1.09 to 1.28). The two may share some of the same people.",
    ],
    unknown: [
      "Whether eating less saturated fat helps people live longer. The Cochrane review found little or no effect on deaths. (It is dated 2015 here, but its abstract describes searches up to October 2019, so it is a later update.)",
      "Which older trials should count. The authors of the 2016 re-analysis say unpublished results have made the benefit look larger than it is.",
      "Whether the food matters more than the fat. The 2020 review argues that whole-fat dairy, unprocessed meat and dark chocolate are not linked to more cardiovascular disease.",
    ],
    records: ["QB7MKWLZ", "Q72467Z3"],
  },
  {
    slug: "is-ego-depletion-real", library: "ego-depletion",
    question: "Is ego depletion real?",
    answer: "Ego depletion, the idea that self-control weakens after use, looks tiny or absent with the short tasks most studies use. Three projects run in many labs found effects of 0.04, 0.10 and 0.06. A 2025 project with a harder task of 30 to 40 minutes found 0.31 to 0.35, and our library holds no separate repeat.",
    published: "2026-12-31", updated: "2027-01-01",
    numbers: [
      { wid: "W2499154041", value: "d = 0.04", what: "Effect in the 2016 project: 23 labs, 2,141 people. The range included zero." },
      { wid: "W3014898655", value: "d = 0.10", what: "Effect in the 2020 project: 12 labs, 1,775 people. Small, and statistically significant." },
      { wid: "W3119325546", value: "d = 0.06", what: "Effect in the 2021 project: 36 labs, 3,531 people, about 30% of them left out under rules set in advance. Not significant. With everyone included it was 0.08, which was significant." },
      { wid: "W4415250348", value: "d = 0.31 to 0.35", what: "Effect in the 2025 project: 2,078 people and a demanding task of 30 to 40 minutes." },
    ],
    asked: [
      { q: "What is ego depletion?", a: "The idea that self-control gets weaker after you use it, so that one hard task leaves less for the next. Most studies test it with a tiring task followed by a second task that needs self-control." },
      { q: "Why did older studies find a larger effect?", a: "Studies that find nothing are published less often. A 2010 review found an average effect of 0.62. A 2014 re-analysis of its data corrected for this and could not tell the effect from zero." },
      { q: "Does a longer task make a difference?", a: "Perhaps. The 2025 project used 30 to 40 minutes and found a clear effect. But a 2023 study of 180 people found weaker grip endurance after a 10-minute task and not after 5 or 20 minutes, so longer does not simply mean more." },
    ],
    discuss: [
      "Early papers reported an effect, and three later projects in many laboratories found little or none, and a fourth, with a longer task, found one. What could explain this?",
      "What does it mean to fix a plan before looking at the data, and why might it change the result?",
      "The effect may depend on how long the tiring task is. How would you test that fairly?",
      "When two supporters of a theory defend it, what should you look for in their argument?",
    ],
    sides: [
      { says: "Little or no effect", papers: [
        { wid: "W3119325546", quote: "Confirmatory tests found a nonsignificant result ( d = 0.06)." },
        { wid: "W2499154041", quote: "the size of the ego-depletion effect was small with 95% confidence intervals (CIs) that encompassed zero (d = 0.04, 95% CI [-0.07, 0.15]" },
        { wid: "W2787361202", quote: "Although we used a large sample of more than 2000 participants for our analyses, we did not find any significant evidence of ego depletion" },
        { wid: "W2186516452", quote: "We find very little evidence that the depletion effect is a real phenomenon, at least when assessed with the methods most frequently used in the laboratory." },
        { wid: "W2007393966", quote: "we found very strong signals of publication bias, along with an indication that the depletion effect is actually no different from zero" }] },
      { says: "There is an effect", papers: [
        { wid: "W4415250348", quote: "Results consistently demonstrated significant ego depletion effects (d = 0.31 to 0.35) with minimal heterogeneity (I 2 = 0)." },
        { wid: "W3014898655", quote: "Data from 12 labs across the globe (N = 1,775) revealed a small and significant ego depletion effect, d = 0.10." },
        { wid: "W2060763381", quote: "Results revealed a significant effect of ego depletion on self-control task performance." },
        { wid: "W2529112977", quote: "Despite these serious problems, the Carter et al. (2015) meta-analysis results actually indicate that there is a real depletion effect - contrary to their title." }] },
      { says: "Longer tasks, with mixed results", papers: [
        { wid: "W2921388073", quote: "A significant ego-depletion effect was found in Study 1 (greater interference effect and accuracy decline in high inhibition demands than in control condition) but not in Study 2." },
        { wid: "W4377292348", quote: "In the handgrip task, endurance performance was worse following incongruent word Stroop than congruent word Stroop for 10-min tasks but not 5-min and 20-min tasks." }] },
    ],
    differ: [
      "How hard and how long the tiring task is. In the 23-lab project of 2016 it took seven and a half minutes. In the 2025 project a demanding task took 30 to 40 minutes, and its authors argue that a more intense task is needed to see the effect.",
      "Unpublished results. Studies that find nothing are published less often. The 2014 paper re-analysed the data of the 2010 review, which had an average effect of 0.62. After correcting for this, it could not tell the effect from zero. That is why the 2010 review counts for less here.",
      "How the older studies are read. The 2015 set of meta-analyses found very little evidence. Two supporters of the theory replied in 2016 that it left out many of the best studies and that its own numbers show an effect. One of them, Roy Baumeister, is a leading author of the theory.",
      "Plans fixed in advance. The projects of 2016, 2020 and 2021 registered their plans before analysing the data, which leaves less room for chance findings. The abstract of the 2025 project does not say whether it did.",
      "Who did the work. The 2020 and 2025 projects, which found an effect, have the same lead author. The 2014 and 2015 papers, which found little or none, share two authors. Neither pair is fully independent.",
      "Different tasks. The projects used different ways of tiring people’s self-control and of measuring it afterwards.",
    ],
    unknown: [
      "Whether the larger effect of long tasks holds up. The 2025 result points that way, but an earlier paper that used one hour of tiring work found an effect in one experiment (82 people) and not in the other (52 people). A 2023 study of 180 people found weaker grip endurance after a 10-minute task but not after 5 or 20 minutes, so longer does not simply mean more.",
      "Whether it depends on how tired people feel. The 36-lab project saw a larger effect in people who reported more fatigue, but that was an exploratory result.",
    ],
    records: ["QZ6XTO7L", "QGESHM3J"],
  },
  {
    slug: "is-willpower-a-limited-resource", library: "ego-depletion",
    question: "Is willpower a limited resource?",
    answer: "The evidence that willpower is a supply that runs out is weak and disputed. Early papers proposed one, but three large projects run in many labs found little or no drop in self-control after a short tiring task. A 2025 project found a drop after a long one, but tiring is not proof that a supply ran out.",
    published: "2026-12-31", updated: "2027-01-01",
    numbers: [
      { wid: "W2499154041", value: "d = 0.04", what: "Drop in self-control after a short tiring task in the 2016 project: 23 labs, 2,141 people. The range included zero." },
      { wid: "W3014898655", value: "d = 0.10", what: "The same kind of test in 2020: 12 labs, 1,775 people. Small, and statistically significant." },
      { wid: "W3119325546", value: "d = 0.06", what: "The same kind of test in 2021: 36 labs, 3,531 people, about 30% of them left out under rules set in advance. Not significant. With everyone included it was 0.08, which was significant." },
      { wid: "W4415250348", value: "d = 0.31 to 0.35", what: "The 2025 project: 2,078 people and a demanding task of 30 to 40 minutes." },
    ],
    asked: [
      { q: "Does sugar restore willpower?", a: "Papers disagree. A 2007 paper reported that self-control uses up blood glucose and that a glucose drink undid the effect of a tiring task. In a 2014 experiment with 70 people, a sugary drink did not." },
      { q: "Does it matter whether you believe willpower is limited?", a: "Studies disagree. Experiments published in 2010 found that people who saw self-control as not limited showed no drop after a tiring task. A 2023 repeat of one of them with 187 people did not find this, and nor did the project in 36 labs." },
      { q: "If it is not a supply, why does self-control slip?", a: "One proposal, from a 2011 paper, is that the brain has enough resources and spends them on what matters most to the person. That is an argument with predictions to test, not a finished answer." },
    ],
    discuss: [
      "What is the difference between “self-control gets worse after use” and “a supply has run out”?",
      "What evidence would show that willpower is a real supply, and not a change in motivation or attention?",
      "One explanation is about what people believe. How could an experiment separate belief from tiredness?",
      "Which paper here would you trust most, and what would change your mind?",
    ],
    sides: [
      { says: "Self-control uses up a limited supply", papers: [
        { wid: "W3124686", quote: "A program of laboratory studies suggests that self-control depends on a limited resource, akin to energy or strength." },
        { wid: "W2146569853", quote: "A single act of self-control causes glucose to drop below optimal levels, thereby impairing subsequent attempts at self-control." },
        { wid: "W4402300076", quote: "Recent challenges offered alternative explanations (which have largely failed) and questioned replicability (which has now been well established)." },
        { wid: "W2529112977", quote: "Despite these serious problems, the Carter et al. (2015) meta-analysis results actually indicate that there is a real depletion effect - contrary to their title." }] },
      { says: "It is not a supply that runs out", papers: [
        { wid: "W2186516452", quote: "Our results strongly challenge the idea that self-control functions as if it relies on a limited psychological or physical resource." },
        { wid: "W2152858830", quote: "the brain has both sufficient resources and resource delivery mechanisms with which to support self-control but that these resources are allocated in accordance with personal priorities" },
        { wid: "W2134461388", quote: "Results suggest that sugar consumption does not counteract ego depletion even when dissimilar self-control tasks are used." }] },
      { says: "Does self-control drop after use at all?", papers: [
        { wid: "W3119325546", quote: "Hence, preregistered analyses did not find evidence for a depletion effect." },
        { wid: "W2499154041", quote: "the size of the ego-depletion effect was small with 95% confidence intervals (CIs) that encompassed zero (d = 0.04, 95% CI [-0.07, 0.15]" },
        { wid: "W3014898655", quote: "Data from 12 labs across the globe (N = 1,775) revealed a small and significant ego depletion effect, d = 0.10." },
        { wid: "W4415250348", quote: "Results consistently demonstrated significant ego depletion effects (d = 0.31 to 0.35) with minimal heterogeneity (I 2 = 0)." }] },
      { says: "Is it about what people believe?", papers: [
        { wid: "W2118108696", quote: "People who viewed the capacity for self-control as not limited did not show diminished self-control after a depleting experience." },
        { wid: "W4382601574", quote: "our results cast doubts on the claim that an individual's view of whether willpower is limited or not affects one's susceptibility to the ego-depletion effect" }] },
    ],
    differ: [
      "Two questions get mixed up: whether self-control drops after use, and why. Even a clear drop could mean that people run out, or that they choose to spend less effort.",
      "Different kinds of paper. The glucose paper of 2007 reports experiments. The 2011 reply is an argument from evolution and physiology, with new predictions to test. All four papers quoted for the limited supply (2002, 2007, 2016 and 2024) share an author, Roy Baumeister, who defends the theory, so they are not independent voices.",
      "Size and planning. The projects of 2016 (23 labs, 2,141 people), 2020 (12 labs, 1,775 people) and 2021 (36 labs, 3,531 people) set out their methods in advance, so they count for more here than single small studies.",
      "Length of the tiring task. The project of 2016 used seven and a half minutes; the 2025 one used 30 to 40 minutes.",
    ],
    unknown: [
      "What a supply would physically be. Glucose is one suggestion, and it is disputed. In a small 2014 experiment (70 people), a sugary drink did not undo the effect of a tiring task.",
      "Whether beliefs about willpower matter. The 2010 studies found that they do. A 2023 repeat of one of them with 187 people did not find it, and nor did the 36-lab project.",
      "Whether the drop after long tasks will be found again by others.",
    ],
    records: ["QJA63EJ5", "QNJTRP42", "QS3UCEIJ", "Q4QNZ3VV"],
  },
  {
    slug: "does-growth-mindset-work", library: "growth-mindset",
    question: "Does growth mindset work?",
    answer: "Growth mindset lessons raise school grades very little, if at all, on average. A 2022 review of 63 studies found a tiny effect that was no longer significant after correcting for possible unpublished results. Some large US trials do find gains for lower-achieving students, while large trials in Argentina and Indonesia found no gain in achievement or exam scores.",
    published: "2026-12-31", updated: "2027-01-01",
    numbers: [
      { wid: "W4308060187", value: "0.05", what: "Average effect on achievement across 63 studies with 97,672 students. Not significant after correcting for possible unpublished results." },
      { wid: "W4308060187", value: "0.02", what: "The same effect in the six highest-quality studies: not significant." },
      { wid: "W4282843755", value: "2.81 grade percentage points", what: "Gain for struggling students in a US trial where teachers gave the lessons: 1,996 students, 50 teachers." },
      { wid: "W4410037146", value: "−0.01 to +0.065", what: "Range of effects in the strongest of 24 randomised trials: none to very small." },
    ],
    asked: [
      { q: "Who gains from growth mindset lessons?", a: "Lower-achieving students, in some US trials. A national trial found better grades for them, and a 2022 trial found 2.8 percentage points for struggling students. The 2022 review, though, found that no factor suggested by the theory made a significant difference." },
      { q: "Why do studies of growth mindset disagree?", a: "Quality and authorship may explain part of it. In the 2022 review, the six highest-quality studies together showed no significant effect, and authors with a financial interest in good results reported larger effects. Defenders of the theory reply that effects differ between people and settings." },
      { q: "Has it worked outside the United States?", a: "Results are mixed. Large programmes in Argentina and Indonesia did not raise achievement or exam scores. A trial with 1,766 Chinese primary school students reported some protection against falling achievement three months later." },
    ],
    discuss: [
      "The average effect is small, but some groups may gain more. When is it fair to report a result for one group only?",
      "Some studies were written by people who could gain from good results. How should readers take that into account?",
      "Why might the same short lesson work in one school and not in another?",
      "A school has limited time and money. What would you want to know before it chose this programme?",
    ],
    sides: [
      { says: "Little or no effect on achievement", papers: [
        { wid: "W4308060187", quote: "We conclude that apparent effects of growth mindset interventions on academic achievement are likely attributable to inadequate study design, reporting flaws, and bias." },
        { wid: "W4410037146", quote: "growth mindset interventions targeted for school‐age students, do not have much or any relevant impact in academic achievement" },
        { wid: "W3045095368", quote: "neither version of the intervention raised students’ national exam scores or aspirations for higher education levels weeks after it ended" },
        { wid: "W3044669906", quote: "Yet, I find no evidence that it affected students’ propensity to find tasks less intimidating, school climate, school performance, achievement, or post-secondary plans." }] },
      { says: "A gain for some students", papers: [
        { wid: "W2964722401", quote: "improved grades among lower-achieving students and increased overall enrolment to advanced mathematics courses in a nationally representative sample of students in secondary education in the United States" },
        { wid: "W4282843755", quote: "The intervention improved the grades of struggling students in the target class by 0.27 standard deviations, or 2.81 grade percentage points." },
        { wid: "W4380302581", quote: "The intervention also substantially improved student achievement in socioeconomically disadvantaged classes, reducing inequality in educational outcomes." },
        { wid: "W4387563413", quote: "the growth mindset intervention to some extent protected students' academic achievement from a downward trajectory at follow-up" },
        { wid: "W2789363920", quote: "Overall effects were weak for both meta-analyses. However, some results supported specific tenets of the theory, namely, that students with low socioeconomic status or who are academically at risk might benefit from mind-set interventions." }] },
      { says: "Two of the theory’s researchers defend it", papers: [
        { wid: "W3116178148", quote: "large-scale studies, including preregistered replications and studies conducted by third parties (such as international governmental agencies), justify confidence in growth mindset research" }] },
      { says: "A broad benefit, on weaker evidence", papers: [
        { wid: "W4392863705", quote: "provide evidence of the positive impact of growth mindset interventions on students' academic achievement, motivation, engagement, resilience, and persistence" }] },
    ],
    differ: [
      "Who is counted. The US national trial set out in advance to look at lower-achieving students. An average over all students can hide a gain in one group.",
      "The quality of the studies. In the 2022 review, the six highest-quality studies together showed no significant effect. In the 2025 review of 24 randomised trials, the strongest ones found effects between −0.01 and +0.065.",
      "Who ran them. The 2022 review found larger effects in studies by authors with a financial interest in good results.",
      "What the trials did. The US national trial was a short online lesson, and grades changed where classmates’ norms fitted its message. In the 2022 US trial teachers gave the lessons. The 2023 trial (319 teachers, 11,560 students) did not teach the students at all: it encouraged teachers to support growth-mindset ideas in class.",
      "The programmes in Argentina and Indonesia. In Argentina, students read, wrote a letter to a classmate and posted it in class. The programme in Indonesia also taught students to manage their feelings and behaviour.",
      "Who is speaking. The 2020 paper that defends the research is by David Yeager and Carol Dweck, who are also authors of the US national trial. Yeager is an author of the 2023 trial too. The paper argues that effects differ between people and settings. On the other side, the 2018 meta-analyses and the critical 2022 review share two authors.",
      "Kinds of evidence. The 2024 paper is a qualitative review of documents, not a trial or a pooled analysis, so it counts for little here.",
    ],
    unknown: [
      "Who gains, and how reliably. The US trials of 2019 and 2022 found gains in lower-achieving or struggling students, the 2023 trial found them in disadvantaged classes, and the 2018 meta-analyses point the same way.",
      "Whether some students gain more than others. The 2022 review found that no factor suggested by the theory made a significant difference, and the trial in Argentina saw little sign that any group did better. In Indonesia the effects on study habits and social skills were stronger for disadvantaged students, though exam scores overall did not rise.",
      "Which settings help. The US results suggest that the setting matters, but not in a simple way. In the 2022 trial, gains were largest for students whose teachers had believed, before the lessons, that ability is fixed.",
      "Whether other things change. In Indonesia, some study habits and social skills shifted, but that was measured only weeks after the programme ended.",
    ],
    records: ["QJ7YKC5O"],
  },
  {
    slug: "social-media-teen-mental-health", library: "social-media-teen-mental-health",
    question: "Does social media cause mental health problems in teens?",
    answer: "Social media has not been shown to cause mental health problems in teens. Large reviews mostly find a very small link with symptoms such as anxiety and depression, though some find a clearer one, above all in girls. A link does not show which causes which, and experiments that cut use disagree.",
    published: "2026-12-31", updated: "2027-01-01",
    numbers: [
      { wid: "W7221031988", value: "r = .08", what: "Link between social media use and depression in 12 studies, where 1 would be a perfect match. For anxiety it was 0.093, in five studies." },
      { wid: "W4399969066", value: "1 094 890 adolescents", what: "Young people in the 143 studies of a 2024 review. Among those with mental health conditions, the link with time spent was 0.08." },
      { wid: "W4224326984", value: "OR = 1.72", what: "Odds of depression symptoms in girls with more time on social media: 72% higher. In boys the figure was 1.20, or 20% higher." },
      { wid: "W7238754392", value: "close to 95%", what: "Young adults who did not keep to their social media limits in the last study of a 2026 paper, which found no benefit from limits." },
    ],
    asked: [
      { q: "Does cutting down on social media improve mental health?", a: "Experiments disagree. Two that set daily limits saw depression fall more in the group that cut use over three weeks. A 2026 paper with four studies of young adults found no benefit, and many people did not keep to the limits. A Danish study of 1,095 people found better well-being after a week without Facebook. Most of these tested undergraduates or adults, not younger teens." },
      { q: "Are girls more affected than boys?", a: "Some papers suggest so. One 2022 review found a stronger link with depression symptoms in girls than in boys, and a 2022 re-analysis points the same way. A study of 25,629 pupils in Greater Manchester found no link over time in either." },
      { q: "Which comes first, the use or feeling worse?", a: "It is not settled. A study of 11,876 US children found that a rise in a child’s own use came before slightly more depressive symptoms, and that depressive symptoms did not come before more use. The Greater Manchester study found no link from use to later symptoms." },
    ],
    discuss: [
      "If teens who use social media more feel worse, which explanations are possible? List at least three.",
      "Some experiments asked people to cut their use. Who took part, and can the results be applied to younger teens?",
      "What counts as “using social media”? How could the definition change the result?",
      "Two groups of researchers read the same experiments differently. What would you check first?",
    ],
    sides: [
      { says: "A link with worse mental health, from very small to moderate", papers: [
        { wid: "W7221031988", quote: "Twelve studies examined depression outcomes (pooled r = .08, 95% CIs [0.04, 0.11]), and five studies examined anxiety (pooled r = 0.093, 95% CIs [0.059, 0.126]), showing very small linear effects." },
        { wid: "W4399969066", quote: "In these samples, a positive and significant meta-correlation was found between social media use and internalizing symptoms, both for time spent (n = 2893; r, 0.08; 95% CI, 0.01 to 0.15; P = .03; I2, 57.83)" },
        { wid: "W4224326984", quote: "Overall, more TSSM was significantly associated with a higher risk of depression symptoms (OR = 1.60, 95%CI: 1.45 to 1.75) with high heterogeneity" },
        { wid: "W4210719381", quote: "among girls, there is a consistent and substantial association between mental health and social media use (median betas from -0.11 to -0.24)" },
        { wid: "W4410551898", quote: "reporting higher than person-level mean social media use in years 1 and 2 after baseline was associated with greater depressive symptoms in the subsequent year" },
        { wid: "W7225428345", quote: "Social media use was significantly associated with worse mental health (r = 0.308, 95%CI: 0.239–0.374, p < 0.001) with high heterogeneity" }] },
      { says: "No link, or weak and inconsistent evidence", papers: [
        { wid: "W4403099543", quote: "Results indicated that the current pool of research is unable to support claims of harmful effects for social media use on youth internalizing disorders." },
        { wid: "W7123791431", quote: "There was no evidence that time spent on social media or gaming frequency predicted later internalizing symptoms among girls or boys." },
        { wid: "W3195706482", quote: "Results showed that most reviews interpreted the associations between social media use and mental health as 'weak' or 'inconsistent,' whereas a few qualified the same associations as 'substantial' and 'deleterious.'" }] },
      { says: "Experiments that cut use", papers: [
        { wid: "W4395011842", quote: "Compared to the control group, the intervention group showed significantly greater reductions in symptoms of depression, anxiety, and FoMO, and greater increases in sleep." },
        { wid: "W2899535553", quote: "The limited use group showed significant reductions in loneliness and depression over three weeks compared to the control group." },
        { wid: "W2549950368", quote: "taking a break from Facebook has positive effects on the two dimensions of well-being: our life satisfaction increases and our emotions become more positive" },
        { wid: "W7238754392", quote: "instructing young adults to limit social media use to 30 min or 60 min a day did not enhance well-being compared with young adults using it as usual" }] },
      { says: "A dispute about the experiments", papers: [
        { wid: "W4409639536", quote: "We argue that this conclusion is invalid due to a fundamental conceptual flaw: the review blends together methods, durations, and outcomes in ways that render the resulting findings uninterpretable while also omitting key results." }] },
    ],
    differ: [
      "How the studies were done. The 2026 review of 37 studies kept studies that followed young people over time, plus one experiment. Its figures come from 12 studies of depression and five of anxiety, and are about 0.08 to 0.09 on a scale where 1 is a perfect match.",
      "Who was studied. In the 2024 review of 143 studies, the link of 0.08 (1 would be a perfect match) is for young people with mental health conditions, and the review says the general population looks much the same.",
      "Why one review counts for less. The 2026 review of 12 studies found a link of 0.308, where 1 would be a perfect match. Its studies vary a great deal, and its abstract does not say that they followed young people over time, so we give it less weight.",
      "Even large studies that followed children over time disagree. One of 11,876 US children found that a rise in a child’s own use came before slightly more depressive symptoms. One of 25,629 pupils in Greater Manchester found no such pattern.",
      "What is counted as use. The 2022 paper re-analysed data from which others had reported a tiny link. Looking at social media alone, and at girls alone, it found a larger one.",
      "Who took part in the experiments. The one that found lower depression and anxiety tested 220 people aged 17 to 25 who were already distressed. In the 2018 study of 143 undergraduates, depression fell more in the group that cut use, but anxiety fell in both groups. The Danish study of 1,095 people measured well-being after one week without Facebook, not illness.",
      "Whether people kept to the limits. The 2026 paper, with four studies of young adults, found no benefit from limiting social media. Many people did not keep to the limits: in its last study, close to 95% did not.",
      "How experiments are pooled. The commentary quoted here disputes a 2024 review by Christopher Ferguson, which concluded that experiments undermine the claim that cutting social media time would improve mental health. That review is not in our library. Ferguson also led the review of 46 studies quoted above, which is a different paper. Jonathan Haidt, one of the two authors of the commentary, also co-wrote the 2022 re-analysis quoted above.",
    ],
    unknown: [
      "Which way it runs: whether use harms mental health, whether young people who feel worse use it more, or both.",
      "What cutting use would do for younger teenagers. Three of the experiments quoted here tested undergraduates, young adults or people aged 17 to 25. The abstract of the Danish one gives no ages.",
      "Who is most affected. One review found a stronger link with depression in girls than in boys, and the 2022 re-analysis points the same way. The Greater Manchester study found no link in either.",
    ],
    records: ["QZXX5YSU"],
  },
  {
    slug: "screen-time-anxiety-teens", library: "social-media-teen-mental-health",
    question: "Does screen time cause anxiety in teens?",
    answer: "Screen time has not been shown to cause anxiety in teens. Young people with more screen time do report more anxiety, but most of that evidence measures both at the same moment. Studies that follow young people over time find a small link or none, and the trials we quote mostly tested young adults.",
    published: "2026-12-31", updated: "2027-01-01",
    numbers: [
      { wid: "W7214684264", value: "OR 1.40", what: "Odds of anxiety with more screen time, pooled from 17 studies of ages 6 to 19: 40% higher. Mostly measured at one moment." },
      { wid: "W3139313496", value: "Thirty-five studies", what: "Studies over time in a 2021 review. It found a small link with later depression, and not enough evidence of one with anxiety." },
      { wid: "W4409709971", value: "4058 adolescents", what: "Australian teenagers. Screen time and anxiety went together when measured at the same time, and not a year later." },
    ],
    asked: [
      { q: "How many hours of screen time are too many?", a: "The papers here do not give a limit. The 2026 review saw the odds of anxiety rise gradually with more screen time, with no clear cut-off. Two other papers report links above about one hour, or from three to four hours a day. These are links, not safe limits." },
      { q: "Could anxiety lead to more screen time?", a: "It could. The authors of the Australian study suggest the link may run both ways. For depression, a 2021 review found little evidence of this. In a Norwegian study of 23,790 teenagers, a large part of the link between screens and mental health seemed to come from shared genetic risk." },
      { q: "Would cutting screen time lower anxiety?", a: "For teenagers this is not known. In distressed people aged 17 to 25, limiting social media lowered anxiety more than in a comparison group. In undergraduates, anxiety fell in both groups." },
    ],
    discuss: [
      "Why is measuring screen time and anxiety at the same moment weaker than following people over time?",
      "People often misjudge their own screen time. How could that affect a study?",
      "Which other things in a teenager’s life could raise both screen time and anxiety?",
      "Plan a fair test of cutting screen time in your age group. What would you measure, and for how long?",
    ],
    sides: [
      { says: "More screen time goes with more anxiety", papers: [
        { wid: "W7214684264", quote: "Greater screen exposure was associated with higher odds of anxiety, supporting a graded pattern without a discrete threshold." },
        { wid: "W4414767826", quote: "Spending 3-4 h/day or more on any screen-based activity was associated with increased odds of a lifetime diagnosis of depressive, anxiety/stress-related, and hyperkinetic disorders." },
        { wid: "W2896921383", quote: "Among 14- to 17-year-olds, high users of screens (7+ h/day vs. low users of 1 h/day) were more than twice as likely to ever have been diagnosed with depression (RR 2.39, 95% CI 1.54, 3.70), ever diagnosed with anxiety (RR 2.26, CI 1.59, 3.22)" },
        { wid: "W4367180642", quote: "Higher screen time was longitudinally associated with higher anxiety and depression symptoms at one-year follow-up in adolescents." },
        { wid: "W4403162922", quote: "Higher total screen time was associated with all mental health symptoms in adjusted models, and the association was strongest for depressive (B = 0.10, 95% CI 0.06, 0.13, p < 0.001)" }] },
      { says: "Little or no link over time, or with well-being", papers: [
        { wid: "W3139313496", quote: "evidence to support longitudinal associations between screen time and other internalising mental health symptoms, including anxiety, self-esteem, and general internalising problems, was lacking" },
        { wid: "W4409709971", quote: "Each additional hour of screen time corresponded with only a .15 increase in depression at 12 months and showed no association with anxiety at 12 months." },
        { wid: "W2934563845", quote: "We found little evidence for substantial negative associations between digital-screen engagement-measured throughout the day or particularly before bedtime-and adolescent well-being." }] },
      { says: "Trials that cut use, in older groups", papers: [
        { wid: "W4395011842", quote: "Compared to the control group, the intervention group showed significantly greater reductions in symptoms of depression, anxiety, and FoMO, and greater increases in sleep." },
        { wid: "W2899535553", quote: "Both groups showed significant decreases in anxiety and fear of missing out over baseline, suggesting a benefit of increased self-monitoring." },
        { wid: "W7238754392", quote: "instructing young adults to limit social media use to 30 min or 60 min a day did not enhance well-being compared with young adults using it as usual" },
        { wid: "W4407842408", quote: "significant post-intervention (t1) effects of small to medium size were observed on well-being (η2 = .053), depressive symptoms (η2 = .109), sleep quality (η2 = .048), and stress (η2 = .085)" }] },
    ],
    differ: [
      "Same moment or later. In the Australian study of 4,058 teenagers, screen time and anxiety went together when measured at the same time, and not a year later. The US study of 40,337 children aged 2 to 17 measured both at one time only.",
      "Studies over time also differ. The Canadian study of 17,174 students did find a link a year later. Its authors call the effects small, but think they matter across a whole population. A US study that followed 9,538 children, aged 9 to 10 at the start, for two years found a very small link with anxiety symptoms reported by parents. Both came out after the 2021 review.",
      "Something else behind both. In the Norwegian study of 23,790 teenagers, a large part of the link between screens and mental health seemed to come from shared genetic risk, not from screens.",
      "How screen time was measured. The study of three countries used time diaries, and its authors say the usual self-reports are inaccurate. The Canadian study used self-reports.",
      "What was measured. Most of these papers report on anxiety. The 2021 review covered depression, anxiety and similar problems together. The study of three countries looked at well-being more widely, not anxiety by itself. The US study of 40,337 children covered both well-being and diagnoses of anxiety, and its anxiety figure above is for ages 14 to 17.",
    ],
    unknown: [
      "Which comes before the other. The Australian authors suggest it may run both ways, and ask for experiments.",
      "What cutting screen time would do for teenagers’ anxiety. The trials here tested older people. One in distressed 17 to 25-year-olds found less anxiety after limiting social media. One in undergraduates found that anxiety fell in both groups.",
      "What trials without an anxiety result leave open. A 2025 trial in students aged about 23 cut phone time and saw better mood and less stress. A 2026 paper with four studies of young adults found that limiting social media did not improve well-being, and many people did not keep to the limits. Neither abstract reports anxiety.",
      "Which kinds of screen use matter. The strength of the link varied by type in both the Canadian study and the 2026 review.",
    ],
    records: ["QJDK52SA", "QQLCY23K"],
  },
  {
    slug: "is-stereotype-threat-real", library: "stereotype-threat",
    question: "Is stereotype threat real?",
    answer: "If stereotype threat is real, it looks small in real tests. Early experiments found that reminders of a stereotype lowered scores for Black students and for girls and women in maths. But a registered study of 2,064 Dutch students found no effect on girls, and a 2019 review puts the effect in real testing between negligible and small.",
    published: "2026-12-31", updated: "2027-01-01",
    numbers: [
      { wid: "W2170594921", value: "|.26|", what: "Average effect across experiments in the 2008 review." },
      { wid: "W2946059574", value: "d = -.14", what: "Average effect in the 2019 review, in conditions likely in real testing." },
      { wid: "W2914817272", value: "N = 2064", what: "Dutch students in a registered study, which found no effect on girls’ maths." },
      { wid: "W2113118428", value: "931 students", what: "School students in three studies that found no effect on girls’ maths." },
    ],
    asked: [
      { q: "What is stereotype threat?", a: "The idea that being at risk of confirming a negative stereotype about your group can lower how well you do, for example on a test." },
      { q: "Does it lower girls’ and women’s maths scores?", a: "Papers disagree. A 2008 review of experiments found an effect in women. A 2012 review found it only in studies that adjusted scores for earlier maths results. Two later projects with school students, 931 and 2,064 of them, found none in girls." },
      { q: "Does this page cover older people or immigrants?", a: "No. It is mainly about Black students, girls and women. A result for one group may not hold for another." },
    ],
    discuss: [
      "Why might an effect appear in a laboratory but not in a real exam?",
      "Studies that find nothing are published less often. How could that change what a review finds?",
      "One study fixed its plan before the results were known. Why does that matter here?",
      "Two accounts explain the effect in different ways. What experiment could tell them apart?",
    ],
    sides: [
      { says: "Stereotype threat lowers performance", papers: [
        { wid: "W2170594921", quote: "Women experienced smaller performance decrements than did minorities when tests were difficult: mean ds = |.36| and |.43|, respectively." },
        { wid: "W2161923363", quote: "mere salience of the stereotype could impair Blacks' performance even when the test was not ability diagnostic" },
        { wid: "W1985701917", quote: "Both meta-analyses found that, under conditions that reduce psychological threat, stereotyped students performed better than nonstereotyped students at the same level of past performance." },
        { wid: "W2054322260", quote: "Although African American participants underperformed Whites under both standard and high threat instructions, they performed just as well as Whites did under low threat instructions." },
        { wid: "W1970566412", quote: "presenting a reading test as diagnostic of abilities hindered the performance of African American children aware of racial stereotypes but not of those unaware of such stereotypes" },
        { wid: "W1979858110", quote: "It also provided initial evidence for a decrement in 10-year-old girls' mathematics performance when stereotype threat was made salient" },
        { wid: "W1979594809", quote: "a reduction in working memory capacity mediates the effect of stereotype threat on women's math performance" }] },
      { says: "A small effect, or none", papers: [
        { wid: "W2946059574", quote: "the size of the stereotype threat effect that can be experienced on tests of cognitive ability in operational scenarios such as college admissions tests and employment testing may range from negligible to small" },
        { wid: "W2914817272", quote: "Among the girls, we found neither an overall effect of stereotype threat on math performance, nor any moderated stereotype threat effects." },
        { wid: "W2104654767", quote: "Of the unconfounded experiments, only 30% replicated the original." },
        { wid: "W2113118428", quote: "Across studies, we found no evidence that the mathematics performance of school-age girls was impacted by stereotype threat." },
        { wid: "W3193898834", quote: "Model comparisons confirmed that males performed better than females, but the probability of a stereotype threat effect was infinitesimal." },
        { wid: "W2023523906", quote: "This inquiry did not have any effects on the test performance of Black, female, or other subgroups of students that were both statistically and practically significant." }] },
      { says: "Disputes about the evidence", papers: [
        { wid: "W2744784989", quote: "Caution is therefore warranted both for citing Nguyen and Ryan (2008) as evidence of a meaningful stereotype threat effect and for claiming that the stereotype threat effect size is negligible based on these adjustments" },
        { wid: "W1991141478", quote: "their conservative criterion for evidence led them to overlook significant stereotype threat effects with real practical implications" },
        { wid: "W1986188156", quote: "Our original conclusion appears justified: Inquiring about gender and ethnicity did not affect test performance of women or Black students." }] },
      { says: "An effect, but explained differently", papers: [
        { wid: "W2095838314", quote: "Results from 4 experiments support the mere effort but not the working memory interference account." }] },
    ],
    differ: [
      "Laboratory or real test. The main analysis in the 2019 review kept only conditions likely in real testing, and found an average effect of −0.14. That is smaller than the 0.26 of the 2008 review. It also found signs of publication bias, meaning that studies that find nothing go unpublished.",
      "Which group and which test. The 1995 experiments tested Black students on a difficult verbal test. Many of the others here tested girls or women in maths, and a few tested Black students on reading or reasoning. A result for one group may not hold for another.",
      "How much we have on Black students. The studies of Black students quoted here date from 1995 to 2014. Our library holds several more, but none that we found is a large study with a plan fixed in advance.",
      "Two ways of asking. The 2009 paper pooled data from 18,976 students and looked at what happens when threat is reduced. It found that students from groups with a negative stereotype then did better than others with the same past results. That supports an effect, but does not show how large it is in an ordinary exam.",
      "How older experiments were analysed. The 2012 review of women in maths found that the effect appeared just in studies that adjusted scores for earlier maths results.",
      "Plans fixed in advance. The Dutch study was a registered report: its plan was set before the results were known. That, and its size, is why it counts for more here than the small early experiments.",
      "How the stereotype was brought to mind. The study of 931 school students tried three ways, from subtle to direct, and found no effect with any of them.",
      "A dispute about real exams. The 2004 study asked about ethnicity and gender in real exams and saw no meaningful effect. A 2008 re-analysis of its numbers disagrees, and says women did better when the questions came after the test. The original authors replied that the re-analysis was flawed and stood by their result.",
    ],
    unknown: [
      "Whether the effect on Black students would show up in a large study with a plan fixed in advance.",
      "Whether it appears only in very specific situations, which is one explanation the authors of the 931-student study give for finding nothing.",
      "How it would work. One account says the threat takes up working memory; another says people try harder in a way that gets in the way.",
    ],
    records: ["Q74W5Q2Y", "QARXTV62"],
  },
  {
    slug: "moderate-drinking-heart-disease", library: "moderate-drinking-health",
    question: "Is moderate drinking good for your heart?",
    answer: "Light and moderate drinkers have less heart disease than non-drinkers in many studies, but that does not show that alcohol protects them, because they also tend to live in healthier ways. Large genetic studies, which try to get around this, find no sign of protection. Some link more alcohol to more heart disease; others find no clear link.",
    published: "2027-01-01", updated: "2027-01-01",
    numbers: [
      { wid: "W2109129984", value: "0.75 (0.68 to 0.81) for coronary heart disease mortality", what: "Deaths from coronary heart disease in drinkers against non-drinkers, pooled from 31 studies: 25% fewer. This is a link, not proof." },
      { wid: "W2158685553", value: "relative risk = 0.64", what: "Heart disease in people who drank under 30 g of alcohol a day on average and had no heavy sessions: 36% lower than in people who had never drunk." },
      { wid: "W2109003937", value: "odds ratio 0.90 (0.84 to 0.96)", what: "Coronary heart disease in people with a gene variant linked to drinking less: 10% lower odds." },
      { wid: "W4220854628", value: "1.4-fold (95% CI, 1.1-1.8) higher risk of coronary artery disease", what: "For each step up (one standard deviation) in genetically predicted drinking, among 371,463 UK adults." },
    ],
    asked: [
      { q: "Is red wine better for the heart than beer or spirits?", a: "Studies disagree. A 2011 review of studies that gave people alcohol found similar changes in blood markers with wine, beer and spirits. A 2002 review that pooled studies of heart and artery disease found a clearer link with wine than with beer, and a 2003 study of 38,077 male health professionals found that no single drink did better." },
      { q: "Does heavy drinking now and then make a difference?", a: "In a 2014 review, people who drank moderately on average but had heavy sessions had about the same risk of heart disease as people who had never drunk. Those without heavy sessions had a lower risk. This is a link, not proof." },
      { q: "What do the genetic studies add?", a: "They compare people whose genes go with drinking more or less, so that lifestyle matters less. In 261,991 people, those with a variant linked to drinking less had 10% lower odds of coronary heart disease. In a large Chinese study, men whose genes go with more drinking had more strokes, but neither more nor fewer heart attacks." },
    ],
    discuss: [
      "Moderate drinkers often live in healthier ways. How could that make alcohol look protective?",
      "Why might it matter whether the comparison group has never drunk, or has stopped drinking?",
      "One review looked at blood markers and not at heart attacks. What can markers tell us, and what can they not?",
      "What kind of study could settle whether light drinking helps the heart? What would make it hard to run?",
    ],
    sides: [
      { says: "Light or moderate drinking goes with less heart disease", papers: [
        { wid: "W2109129984", quote: "Light to moderate alcohol consumption is associated with a reduced risk of multiple cardiovascular outcomes." },
        { wid: "W2158685553", quote: "Epidemiological evidence for a beneficial effect of low alcohol consumption without heavy drinking episodes is strong, corroborated by experimental evidence." },
        { wid: "W1970605722", quote: "provide indirect pathophysiological support for a protective effect of moderate alcohol use on coronary heart disease" },
        { wid: "W2127352171", quote: "Increasing alcohol intake is associated with decreasing risk of myocardial infarction" },
        { wid: "W1981893445", quote: "Moderate alcohol consumption was associated with a decreased risk of myocardial infarction in all three genotype groups" }] },
      { says: "The benefit is doubtful, or drinking less is better", papers: [
        { wid: "W2109003937", quote: "This suggests that reduction of alcohol consumption, even for light to moderate drinkers, is beneficial for cardiovascular health." },
        { wid: "W4220854628", quote: "light alcohol intake was associated with minimal increases in cardiovascular risk, whereas heavier consumption was associated with exponential increases in risk" },
        { wid: "W2163997450", quote: "Although some form of a cardioprotective association was confirmed in all strata, substantial heterogeneity across studies remained unexplained" },
        { wid: "W2166871043", quote: "The influence of uncontrolled or unknown factors on the relationship between alcohol and disease cannot be ruled out." },
        { wid: "W2928401928", quote: "appears in this one study to have little net effect on the risk of myocardial infarction" },
        { wid: "W3193068919", quote: "Alcohol was not protective for any disease outcome with any analysis method, dataset, or strata." }] },
      { says: "It depends on the disease", papers: [
        { wid: "W2599457655", quote: "Heterogeneous associations exist between level of alcohol consumption and the initial presentation of cardiovascular diseases." }] },
    ],
    differ: [
      "Lifestyle. In the UK genetic study of 2022, light and moderate drinkers had healthier habits. Taking those habits into account made the apparent benefit smaller. But a 2006 study of men who all had healthy habits still found fewer heart attacks in some of the moderate drinkers.",
      "Who the non-drinkers are. The 2014 review says that comparing drinkers with people who do not drink now leads to bias. It still found a lower risk in light drinkers when they were compared with people who had never drunk.",
      "Two ways of asking. Most of these studies record what people drink and what happens later. The genetic studies compare people whose genes go with more or less drinking. As general background, that method rests on assumptions of its own.",
      "How people drink. Two people with the same weekly average can drink in different ways. In the 2014 review, heavy sessions went with the loss of the lower risk.",
      "What was measured. The 2011 review of studies that gave people alcohol looked at blood markers such as HDL cholesterol, not at heart attacks.",
      "Which disease. In 1.9 million UK adults, heavy drinkers had more heart failure, more strokes and more deaths from heart disease without earlier warning than moderate drinkers, but slightly fewer heart attacks as the first sign of disease.",
    ],
    unknown: [
      "Whether light drinking has any benefit of its own for the heart. None of the papers quoted here is a long trial that gave people alcohol and counted heart attacks.",
      "How much light drinking matters. The UK genetic study found only minimal increases in risk at light intake.",
      "Whether genes change the picture. A 2001 study found that a variant that slows the breakdown of alcohol went with a stronger benefit. A Danish study of 9,584 people did not find this.",
    ],
    records: ["QJXXSVGT", "QYUTRPSF"],
  },
  {
    slug: "alcohol-dementia-risk", library: "moderate-drinking-health",
    question: "Does drinking alcohol affect the risk of dementia?",
    answer: "Heavy drinking is linked to a higher risk of dementia in several studies, though not in all. Light and moderate drinkers often show a lower risk than non-drinkers, but that may be because some people stop drinking when they are ill. Two genetic studies found no sign of protection, and a UK brain-scan study linked even moderate drinking to shrinkage.",
    published: "2027-01-01", updated: "2027-01-01",
    numbers: [
      { wid: "W4319293951", value: "0.79; 95% CI, 0.77-0.81", what: "Dementia in steady light drinkers against steady non-drinkers, among 3.9 million Korean adults: 21% lower." },
      { wid: "W4319293951", value: "1.08; 95% CI, 1.03-1.12", what: "The same study, steady heavy drinkers: 8% higher." },
      { wid: "W1980542853", value: "the average ratio of risk for cognitive risk (dementia or cognitive impairment/decline) associated with moderate \"social\" (not alcoholic) drinking of alcohol is 0.77", what: "A 2011 pooled analysis, mostly of people aged 55 or older: 23% lower in moderate drinkers than in non-drinkers. It found no clear benefit for how fast test scores fall." },
      { wid: "W2613914741", value: "3.4, 1.4 to 8.1", what: "Odds of shrinkage in one part of the brain (the right hippocampus) in people drinking 14 to 21 units a week, against people who did not drink. 550 UK adults." },
    ],
    asked: [
      { q: "Is wine better for the brain than beer?", a: "That is not settled. A 2011 review found that wine looked better than beer or spirits, but this rested on few studies, and some studies that compared drinks found no difference." },
      { q: "Does cutting down help heavy drinkers?", a: "In the Korean study, people who went from heavy to moderate drinking had an 8% lower risk of dementia than those who kept drinking heavily. People chose for themselves, so this is a link and not proof." },
      { q: "Why do people who stop drinking sometimes have a higher risk?", a: "In the Korean study, people who quit had a higher risk of dementia than people who kept drinking the same amount. One possible reason is that illness makes some people stop. The study could not show why." },
    ],
    discuss: [
      "Why might people who do not drink at all have worse health than people who drink a little?",
      "One study left non-drinkers out on purpose. What problem was that meant to solve, and what might it miss?",
      "Some studies count dementia, some test memory and some scan the brain. How could that lead to different answers?",
      "Dementia develops over many years. How long should a study follow people, and when should it start?",
    ],
    sides: [
      { says: "Light or moderate drinking goes with less dementia or better thinking", papers: [
        { wid: "W4319293951", quote: "decreased risk of dementia was associated with maintaining mild to moderate alcohol consumption" },
        { wid: "W2914535606", quote: "light to moderate alcohol use in middle to late adulthood was associated with a decreased risk of cognitive impairment and dementia" },
        { wid: "W2136975483", quote: "light-to-moderate alcohol consumption is inversely related to incident dementia, also among individuals aged 75 years and older" },
        { wid: "W2077992747", quote: "low to moderate alcohol intake may protect against cognitive decline and dementia" }] },
      { says: "No protection, or harm", papers: [
        { wid: "W2101460954", quote: "Overall, nondrinkers did not differ from light drinkers in dementia risk." },
        { wid: "W2794249441", quote: "Hence, it is concluded that light alcohol intake may not protect cognitive function." },
        { wid: "W2161931816", quote: "Moderate alcohol use is unlikely to be cognitively protective." },
        { wid: "W2991448310", quote: "There was no evidence of a causal association between alcohol consumption, alcohol dependence, or AUDIT, and LOAD." },
        { wid: "W2613914741", quote: "Alcohol consumption, even at moderate levels, is associated with adverse brain outcomes including hippocampal atrophy." }] },
      { says: "Heavy drinking: more risk in several studies, not in all", papers: [
        { wid: "W2134553893", quote: "heavy to excessive drinking does not affect the risk" },
        { wid: "W2914535606", quote: "Heavy alcohol use was associated with changes in brain structures, cognitive impairments, and an increased risk of all types of dementia." },
        { wid: "W4319293951", quote: "sustained heavy drinking was associated with an increased risk of all-cause dementia" }] },
    ],
    differ: [
      "Who the non-drinkers are. Some people stop drinking, or never start, because of their health. The Swedish twin study of 2018 left non-drinkers out for this reason. It found lower scores with more alcohol, even at low levels, but it had only 486 people.",
      "Dementia, thinking or the brain. The Korean and German studies counted dementia. The Swedish study and the genetic study of men in China tested memory and thinking. The UK study of 550 adults scanned the brain. These can give different answers.",
      "Two ways of asking. The genetic studies compare people whose genes go with more or less drinking, so that lifestyle matters less. The 2020 genetic study looked at Alzheimer’s disease. It found no link between drinking and getting it, but did link more drinking to an earlier start.",
      "Shrinkage is not the same as dementia. In the UK brain-scan study, people who drank more did not do worse on word recall, though one test of word-finding fell faster.",
      "Follow-up time. The Korean study followed people for about six years and the German one for three. A Swedish study asked 12,326 people about their drinking in midlife and followed them for 43 years: non-drinkers and light drinkers had about the same risk, and heavy drinkers had more. As general background, dementia can begin long before it is diagnosed, and early illness can change how much people drink.",
    ],
    unknown: [
      "Whether light drinking has any effect of its own on dementia. None of the papers quoted here is a trial that assigned people to drink or not.",
      "What brain changes in moderate drinkers mean for memory later in life.",
      "Whether findings from Korea, southern China, Germany and the UK hold in other places.",
    ],
    records: ["QBH5IVW3", "QEIYZQRV"],
  },
  {
    slug: "ultra-processed-food-cancer", library: "ultra-processed-foods-health",
    question: "Is ultra-processed food linked to cancer?",
    answer: "Some large studies link ultra-processed food to slightly more cancer, but results differ by type of cancer, by sex and by country. Overall cancer risk rose 12% for each extra 10% of this food in a French study, and 2% in a UK one. These studies watch what people eat, so they cannot show that the food causes cancer.",
    published: "2027-01-01", updated: "2027-01-01",
    numbers: [
      { wid: "W2792720753", value: "1.12 (95% confidence interval 1.06 to 1.18)", what: "All cancers, for each extra 10% of ultra-processed food in the diet: 12% more. 104,980 French adults." },
      { wid: "W4318678064", value: "1.02; 95% CI, 1.01-1.04", what: "All cancers, for each extra 10 percentage points: 2% more. 197,426 UK adults." },
      { wid: "W4297274102", value: "1.29, 95% confidence interval 1.08 to 1.53", what: "Bowel cancer in US men who ate the most, against those who ate the least: 29% more. In women there was no such link." },
      { wid: "W3134335340", value: "OR 1.03; 95% CI 0.96 to 1.11", what: "Breast cancer in a Spanish study: no clear link. The same study did link this food to bowel cancer." },
    ],
    asked: [
      { q: "Which cancer has the clearest link?", a: "Bowel cancer comes up most often here. It was linked to this food in US men, in a Spanish study and, for colon cancer, in a study of ten European countries, but not in US women. The European study also pointed to head and neck and liver cancers, and the UK study to ovarian cancer." },
      { q: "Is processed meat the reason?", a: "It may be part of it. In US men, those who ate the most ready-to-eat products made from meat, poultry or seafood had 44% more bowel cancer than those who ate the least. Sugary drinks were also linked to it. But in a US study of growths that can come before bowel cancer, the link stayed when processed meat was left out." },
      { q: "Do people who eat more of it die of cancer more often?", a: "Studies disagree. In the UK, cancer deaths were 6% higher for each extra 10 percentage points of this food. In two groups of US health workers, followed for more than three decades, there was no link." },
    ],
    discuss: [
      "A study finds 12% more cancer. What else would you need to know to judge what that means for one person?",
      "In one study the link was there in men and not in women. What could explain that?",
      "One study asked people with cancer what they used to eat. What can go wrong with that?",
      "Should researchers look at “ultra-processed food” as one group, or at each kind of food by itself? Why?",
    ],
    sides: [
      { says: "More ultra-processed food goes with more cancer", papers: [
        { wid: "W2792720753", quote: "a 10% increase in the proportion of ultra-processed foods in the diet was associated with a significant increase of greater than 10% in risks of overall and breast cancer" },
        { wid: "W4318678064", quote: "higher UPF consumption may be linked to an increased burden and mortality for overall and certain site-specific cancers especially ovarian cancer in women" },
        { wid: "W4297274102", quote: "men in the highest fifth of consumption had a 29% higher risk of developing colorectal cancer" },
        { wid: "W4323308389", quote: "The substitution of 10% of ultra-processed foods with 10% of minimally processed foods was associated with a reduced risk of head and neck cancers (0·80, 0·74-0·88), colon cancer (0·93, 0·89-0·97), and hepatocellular carcinoma (0·73, 0·62-0·86)." },
        { wid: "W3134335340", quote: "Results of this large population-based case-control study suggest an association between the consumption of ultra-processed foods and drinks and colorectal cancer." }] },
      { says: "No link for some cancers, some people, or deaths from cancer", papers: [
        { wid: "W4396779463", quote: "No associations were found for cancer or cardiovascular mortality." },
        { wid: "W4297274102", quote: "No association was observed between overall ultra-processed food consumption and risk of colorectal cancer among women." },
        { wid: "W3134335340", quote: "The corresponding odds for breast (OR 1.03; 95% CI 0.96 to 1.11) or prostate cancer (OR 1.02; 95% CI 0.93 to 1.12) were indicative of no association." }] },
    ],
    differ: [
      "Getting cancer is not the same as dying of it. The US study of health workers that found no link counted deaths from cancer. Most of the others counted new cases.",
      "Which cancer. The studies looked at different ones, and a study that checks dozens of cancers will find some links by chance.",
      "How the studies were done. The Spanish study compared people who already had cancer with people who did not, and asked about their diet. The others recorded diet first and then followed people for years.",
      "Not all separate. The two US papers quoted here share some of the same people: the Nurses’ Health Study and the Health Professionals Follow-up Study.",
      "Diet as a whole. People who eat a lot of this food may eat and live differently in other ways. The French and US studies, and most results of the European one, still showed links after taking the quality of the diet into account. But another paper on the same European group also linked this food to deaths from accidents, which it is unlikely to cause. That suggests that other differences between people play a part.",
    ],
    unknown: [
      "What in the food might matter. The French authors name nutrients, additives, packaging and substances formed during processing, and say that more studies are needed to tell them apart.",
      "Whether eating less of it lowers the risk. None of the papers quoted here is a trial.",
      "Why US men and women differed for bowel cancer.",
    ],
    records: ["QLC7POIY", "QOT3225S"],
  },
  {
    slug: "ultra-processed-food-weight-gain", library: "ultra-processed-foods-health",
    question: "Does ultra-processed food make you gain weight?",
    answer: "Small trials suggest that ultra-processed food can cause weight gain, but the rest of the diet matters. In one trial, nine men gained 1.1 kg more in a week on ultra-processed meals. In another, built on healthy eating guidelines, adults lost weight on both diets, but less on the ultra-processed one. Larger studies over time link this food to obesity.",
    published: "2027-01-01", updated: "2027-01-01",
    numbers: [
      { wid: "W4402529368", value: "1.1 kg more weight", what: "Extra weight gained in one week on ultra-processed meals. Nine Japanese men with overweight or obesity." },
      { wid: "W4402529368", value: "813.5 kcal more per day", what: "Extra energy eaten in that week, when the men could eat as much as they wanted." },
      { wid: "W4412930073", value: "-2.06 (95% confidence interval (CI), -2.99, -1.13)", what: "Weight change in per cent after eight weeks on minimally processed food. On ultra-processed food it was -1.05. Trial of 55 adults in England." },
      { wid: "W3080435270", value: "1.09 (1.05-1.13)", what: "New cases of obesity for each extra 10% of this food in the diet: 9% more. 110,260 French adults." },
    ],
    asked: [
      { q: "Can you lose weight while eating ultra-processed food?", a: "In the English trial people did, when the meals followed the UK’s healthy eating guide: about 1% of their body weight in eight weeks. They lost about 2% on minimally processed meals." },
      { q: "Why would people eat more of it?", a: "One idea is speed. Soft food is eaten faster. In a study of 50 people, meals with a harder texture led to about a quarter less energy eaten. Processing mattered too: people ate the least energy from hard, minimally processed meals and the most from soft, ultra-processed ones." },
      { q: "Is the link with obesity proof?", a: "No. In the large studies people chose their own food, and those who eat more ultra-processed food may differ in other ways. The trials are stronger evidence on cause, but they were small and short." },
    ],
    discuss: [
      "One trial had nine people and lasted a week for each diet. What can it show, and what can it not?",
      "In one trial people lost weight on both diets. Does that mean the kind of food does not matter?",
      "Is it the processing, the softness or the energy in each bite? How would you test them one at a time?",
      "Why might a result from a trial that gives people all their meals not hold in daily life?",
    ],
    sides: [
      { says: "Trials: more weight gained, or less weight lost", papers: [
        { wid: "W4402529368", quote: "During the UPF period, participants gained 1.1 kg more weight (95% confidence interval 0.2 to 2.0; P = .021) and consumed 813.5 kcal more per day" },
        { wid: "W4412930073", quote: "Findings indicate greater weight loss on MPF than UPF diets" }] },
      { says: "Studies that follow or compare people: a link with obesity", papers: [
        { wid: "W3176817348", quote: "UPF consumption was associated with an increased risk of obesity (OR = 1.55; 95% CI: 1.36, 1.77; I2 = 55%)" },
        { wid: "W3080435270", quote: "UPF intake was associated with a higher risk of overweight" },
        { wid: "W3093262577", quote: "higher consumption of ultra-processed food is strongly associated with a higher risk of multiple indicators of obesity in the UK adult population" }] },
      { says: "It may be speed and energy, not processing alone, or the cause is not shown", papers: [
        { wid: "W4366286026", quote: "This has led to recommendations to avoid UPFs despite very limited evidence establishing causality." },
        { wid: "W3006205446", quote: "reported relations between UPF consumption and obesity should account for differences in energy intake rates when comparing unprocessed and ultra-processed diets" },
        { wid: "W4221043735", quote: "food texture-based differences in ER and meal energy density contribute to observed differences in energy intake between minimally processed and ultra-processed meals" }] },
    ],
    differ: [
      "What the diets were like. In the English trial both diets followed national healthy eating guidelines, and people lost weight on both. In the Japanese trial the two sets of meals were matched for energy and main nutrients. In both trials people could eat as much as they wanted.",
      "Size and length. The Japanese trial had nine men and one week on each diet. The English trial had 55 adults and eight weeks on each.",
      "How fast people eat. A 2020 paper pooled 327 foods and found that people take in energy faster from ultra-processed food on average, but with wide differences within each group of foods.",
      "Kinds of evidence. Nine of the 12 studies in the 2021 review measured people only once, so they cannot show whether the food or the weight came first. The French and UK studies followed people over time.",
    ],
    unknown: [
      "Whether the weight difference lasts beyond a few weeks. Neither trial quoted here tested that. Both studied only people with overweight or obesity. An earlier in-patient trial, in which ultra-processed food went with eating more, is mentioned in a 2020 paper quoted here, but our library does not hold it.",
      "Which ultra-processed foods matter. Foods in this group differ a lot in softness and in energy.",
      "Whether a trial of thousands of people over a year or more would find the same.",
    ],
    records: ["QCR7CQUC", "QQGDAXEN"],
  },
  {
    slug: "red-meat-heart-disease", library: "diet-and-mortality",
    question: "Is red meat bad for your heart?",
    answer: "Processed meat, such as bacon and sausages, is linked to more heart disease in several large studies. For unprocessed red meat the link is weaker and less consistent: a 2010 review found none, while several US studies did find one. These studies watch what people eat, so they cannot prove that meat is the cause.",
    published: "2027-01-01", updated: "2027-01-01",
    numbers: [
      { wid: "W2109401990", value: "relative risk per 50-g serving per day=1.42", what: "Coronary heart disease for each 50 g of processed meat a day: 42% more, pooled from five studies." },
      { wid: "W2109401990", value: "relative risk per 100-g serving per day=1.00", what: "Coronary heart disease for each 100 g of unprocessed red meat a day: no link, pooled from four studies." },
      { wid: "W3107159782", value: "1.11 (1.02 to 1.21) for unprocessed red meat", what: "Coronary heart disease for each extra serving a day: 11% more. 43,272 US men." },
      { wid: "W3003923652", value: "1.03 [95% CI, 1.01-1.06]", what: "Heart disease, stroke and heart failure taken together, for each extra two servings a week of unprocessed red meat: 3% more. 29,682 US adults." },
    ],
    asked: [
      { q: "Is processed meat worse than fresh red meat?", a: "In most of the papers here the link is stronger for processed meat. In the 2010 review it was the only one of the two linked to heart disease. Two US studies from 2020 linked both to heart disease or to heart and artery disease as a whole, with slightly larger figures for processed meat. A US study of people aged 65 and over found a clear link only for unprocessed meat." },
      { q: "What happens if people swap red meat for something else?", a: "In a study of US men, one serving a day of nuts, beans or soy in place of red meat went with about 14% less coronary heart disease. This was worked out from what people already ate. Nobody was asked to swap." },
      { q: "Does eating red meat shorten your life?", a: "The link is clearer for processed meat. In a 2013 review, people who ate the most processed meat had 23% more deaths than those who ate the least. For unprocessed red meat the figure was 10%, and could have been chance. A 2012 study of two large US groups did find a link: 13% more deaths for each daily serving." },
    ],
    discuss: [
      "Why might researchers look at processed and unprocessed meat separately?",
      "People who eat a lot of red meat may differ from others in other ways. Which differences would you check first?",
      "If someone eats less meat, they eat more of something else. Why does that matter for the result?",
      "Two groups of experts looked at the same kind of evidence and gave different advice. How is that possible?",
    ],
    sides: [
      { says: "A link with heart disease, even for unprocessed meat", papers: [
        { wid: "W3107159782", quote: "total, unprocessed, and processed red meat intake were each associated with a modestly higher risk of CHD" },
        { wid: "W3003923652", quote: "higher intake of processed meat, unprocessed red meat, or poultry, but not fish, was significantly associated with a small increased risk of incident CVD" },
        { wid: "W2080834606", quote: "higher intakes of red meat, red meat excluding processed meat, and high-fat dairy were significantly associated with elevated risk of CHD" }] },
      { says: "Only processed meat, or not everywhere (the last two are about deaths from any cause)", papers: [
        { wid: "W2513212958", quote: "summary results for the consumption of unprocessed red meat of 100 g day−1 varied from nonsignificant to statistically significantly increased risk" },
        { wid: "W2109401990", quote: "Red meat intake was not associated with CHD (n=4 studies; relative risk per 100-g serving per day=1.00; 95% confidence interval, 0.81 to 1.23; P for heterogeneity=0.36)" },
        { wid: "W1767451415", quote: "The association between unprocessed red meat consumption and mortality risk was found in the US populations, but not in European or Asian populations." },
        { wid: "W2168476314", quote: "After correction for measurement error, higher all-cause mortality remained significant only for processed meat" }] },
      { says: "A dispute about how strong the evidence is", papers: [
        { wid: "W3001349133", quote: "These recommendations are not justified, in large part because of the flawed methodologies used to review and grade nutritional evidence." }] },
    ],
    differ: [
      "Processed or not. Processed meat is smoked, cured or salted. Studies that put all red meat together can hide a difference between the two.",
      "Where people live. A 2015 review found a link between unprocessed red meat and deaths in US studies, but not in European or Asian ones.",
      "When the studies were done. The 2010 review had only four studies on unprocessed red meat and heart disease. The US studies of 2020 are newer. One covered 30 years, from 1986 to 2016.",
      "How the risk is counted. The papers use different servings: 50 g, 100 g, a serving a day or two servings a week. The percentages can’t be compared directly.",
      "The dispute. A group called NutriRECS said that people could go on eating meat as they do, mainly because the evidence was of low certainty. The 2020 paper quoted here says that this judged diet studies by rules made for drug trials. Our library does not hold the NutriRECS papers themselves, so its side is given here only in the words of its critics.",
    ],
    unknown: [
      "Whether red meat itself harms the heart. None of the papers quoted here is a long trial that assigned people to eat it or not.",
      "Why the link with unprocessed meat shows up in US studies and not in others.",
      "How much depends on what people eat instead.",
    ],
    records: ["QB56EXQP"],
  },
  {
    slug: "do-nudges-work", library: "nudge-effectiveness",
    question: "Do nudges really work?",
    answer: "Nudges, small changes in how a choice is set out, can change what people do, but often by less than published papers suggest. In published papers they moved behaviour by 8.7 percentage points on average; in trials by two large US nudge teams, by 1.4. Weak results that were never published can explain the gap.",
    published: "2027-01-01", updated: "2027-01-01",
    numbers: [
      { wid: "W3045217171", value: "8.7 percentage point", what: "Average effect of a nudge in papers published in academic journals." },
      { wid: "W3045217171", value: "1.4 percentage points", what: "Average effect in all the trials of two large US nudge teams: 126 trials with over 23 million people. The authors call this still sizable: 8.1% more than without the nudge." },
      { wid: "W2742773638", value: "d = 0.68", what: "Average effect of defaults, where one option is already chosen for you. 58 studies." },
      { wid: "W4413873099", value: "0.05 percentage points", what: "How much seven email campaigns raised the chance that a customer made a one-time savings deposit, on average. Nearly 2 million customers of a US bank." },
    ],
    asked: [
      { q: "Which nudges work best?", a: "Changing how options are arranged did better than describing them differently or supporting people’s intentions in a 2021 review. Defaults, where one option is already chosen, had a fairly large average effect. Some default studies still found nothing, and two found the opposite." },
      { q: "Do nudges help people eat better?", a: "On average, yes, by a modest amount. A 2016 review found a 15.3% increase in healthier choices, mostly in US studies. A 2017 review found a modest effect on choosing fruit and vegetables, and said that problems in the research had to be fixed before firmer conclusions." },
      { q: "Can a nudge fail?", a: "Yes. A postcard with a fellow farmer’s story had no measurable effect in a trial with over 7,200 Swedish farmers. Six US trials with 1 million observations found no evidence that messages got more low-income families to claim a tax credit. But letters can work well: in a Danish trial of 299,881 people with long-term illness, flu vaccination was 39.6% with an electronic letter and 27.9% without." },
    ],
    discuss: [
      "Journals publish striking results more often than dull ones. How could that change what an average shows?",
      "An effect of 0.05 percentage points is tiny. When could it still be worth having?",
      "Is it fair to nudge people without telling them? Does it depend on the goal?",
      "Design a nudge for your school or workplace. How would you find out whether it works?",
    ],
    sides: [
      { says: "Nudges change behaviour", papers: [
        { wid: "W4403319958", quote: "electronically delivered letter-based nudges markedly increased influenza vaccination compared with usual care among young and middle-aged patients with chronic diseases" },
        { wid: "W4205744578", quote: "choice architecture interventions overall promote behavior change with a small to medium effect size of Cohen's d = 0.45 (95% CI [0.39, 0.52])" },
        { wid: "W2742773638", quote: "While our analysis reveals a considerable influence of defaults (d = 0.68, 95% confidence interval = 0.53–0.83), we also discover substantial variation" },
        { wid: "W2496693855", quote: "nudges resulted in an average 15.3 % increase in healthier dietary or nutritional choices" },
        { wid: "W2716870410", quote: "nudging interventions that aim to increase fruit and/or vegetable choice/sales/servings have a moderately significant effect (d = 0.30)" },
        { wid: "W4281669563", quote: "Results indicate a difference of 3.2 percentage points, which represents a 32% relative increase in the vaccination rate for the opt-out group compared with the opt-in group." }] },
      { says: "Smaller in real use, or nothing at all", papers: [
        { wid: "W3045217171", quote: "Publication bias in the academic journals, exacerbated by low statistical power, can account for the full difference in effect sizes." },
        { wid: "W4413873099", quote: "These campaigns increased the probability of making a one-time savings deposit, on average, by 0.05 percentage points (a 0.51% increase over control)." },
        { wid: "W4414262163", quote: "had no measurable effect on farmers' likelihood of requesting an advisory audit" },
        { wid: "W3184780484", quote: "we find no evidence that they affected households’ likelihood of filing a tax return or claiming the credit" }] },
    ],
    differ: [
      "Which studies are counted. The US nudge teams’ paper includes every trial they ran, good or bad. Reviews of published papers miss studies that found nothing and were never published. The 2021 review itself reports a moderate tilt towards positive results.",
      "The dispute. A 2022 reply to the 2021 review, in the same journal, is titled “No evidence for nudging after adjusting for publication bias”. The journal also published a correction to the review that year. This puts the review’s average, d = 0.45, in dispute. Our library holds neither paper, so their details are not given here.",
      "What the nudge is. Setting a default changes what happens if you do nothing. An email or a postcard only asks. The largest average quoted here, d = 0.68, is for defaults alone.",
      "Size. The trials in the US teams’ paper and the bank study have millions of people, so they can measure very small effects well.",
      "Percentages can mislead. In the Italian vaccine trial, 13.1% took a vaccine when an appointment was already made, against 9.9% when they had to book. That is 3.2 points, or a 32% rise. Both are right.",
      "Kind of choice. In the 2021 review, food choices responded more than other kinds.",
    ],
    unknown: [
      "How large the average effect is once unpublished studies are counted, outside the two US teams.",
      "Whether effects last. Most of the results quoted here are about a single choice or a short campaign. In 38 field experiments with a nudge to save energy at home, most of the saving remained after the nudge ended.",
      "Whether nudges work as well outside wealthy countries. All the studies in the 2016 food review came from them.",
    ],
    records: ["QIKKRTKK", "QLTR7UJW"],
  },
  {
    slug: "working-from-home-productivity", library: "remote-work-productivity",
    question: "Are people more productive when they work from home?",
    answer: "Studies disagree on whether people get more done at home. In a Chinese trial, call centre staff working from home did 13% more. In a later trial, two days a week at home did not change performance, and fewer people quit. But when an Indian technology company moved to home working in the pandemic, productivity fell by 8% to 19%.",
    published: "2027-01-01", updated: "2027-01-01",
    numbers: [
      { wid: "W2161708711", value: "13% performance increase", what: "Call centre staff in China who volunteered, and were then chosen at random to work from home for nine months. Fewer of them quit, but for the same performance they were promoted less often." },
      { wid: "W4399567465", value: "reduced quit rates by one-third", what: "Two days a week at home, in a trial with 1,612 employees of a Chinese technology company. Performance grades did not change." },
      { wid: "W4289449379", value: "productivity fell 8%–19%", what: "Over 10,000 skilled staff of an Indian technology company, before and during home working in the pandemic." },
      { wid: "W4304701065", value: "38% (n = 5) showed negative effects", what: "Share of pandemic-era studies in a 2022 review that found harm. Among studies from before the pandemic, none did." },
    ],
    asked: [
      { q: "Is hybrid work a good middle way?", a: "One large trial supports it. At a Chinese technology company, two days a week at home made no difference to lines of code, or to performance grades and promotions over the next two years, and the rate of quitting fell by a third. A second field experiment also found no difference in performance ratings." },
      { q: "Why did productivity fall in some companies in the pandemic?", a: "At the Indian company, meetings and coordination took more time and uninterrupted hours shrank. In four Japanese manufacturing firms, poor home set-ups and trouble communicating were the main reasons given." },
      { q: "Do people judge their own productivity well?", a: "It is hard to know. Several studies here asked workers to rate themselves, while the hybrid trial used performance reviews and counts of computer code. In that trial, managers expected a loss of 2.6% beforehand and reported a gain of 1.0% afterwards." },
    ],
    discuss: [
      "In one trial people volunteered to work from home first. How could that change the result?",
      "Working from home by choice and being sent home in a pandemic are different. Which matters for deciding what to do now?",
      "How would you measure productivity in a call centre, in a design team and in a school?",
      "A company sees no change in output but fewer people quitting. Is that a success?",
    ],
    sides: [
      { says: "Better, or no worse", papers: [
        { wid: "W2161708711", quote: "Home working led to a 13% performance increase, of which 9% was from working more minutes per shift (fewer breaks and sick days) and 4% from more calls per minute" },
        { wid: "W4399567465", quote: "These results indicate that a hybrid schedule with two days a week working from home does not damage performance." },
        { wid: "W2972558088", quote: "Remote working generally increased job performance, but the effect was greatest for mothers." },
        { wid: "W3128236495", quote: "most of the participants have felt that they have been getting more work done at home as compared to onsite locations" }] },
      { says: "Worse", papers: [
        { wid: "W4289449379", quote: "Hours worked increased, output declined slightly, and productivity fell 8%–19%." },
        { wid: "W4200613994", quote: "workers who worked from home experienced productivity declines more than those who did not" },
        { wid: "W4313891292", quote: "The mean productivity at home has improved by more than 10 percentage points in the past year, although it is still approximately 20% lower than when working in the office." }] },
      { says: "Mixed, or too small to tell", papers: [
        { wid: "W4304701065", quote: "When work-from-home becomes mandatory and full-time, or external factors (i.e., COVID-19 pandemic) are at play, the overall impacts are less positive and can be detrimental to productivity and performance." },
        { wid: "W3033525051", quote: "No univariate differences in work-to-home conflict, work engagement or job performance were found over time." },
        { wid: "W3033525051", quote: "teleworkers reported lower stress, lower work-to-home conflict, higher work engagement and higher job performance on teleworking days compared to non-teleworking days" }] },
    ],
    differ: [
      "Choice or order. In the Chinese call centre people volunteered. In the pandemic many people had to work from home. The 2022 review found better results when working from home was not compulsory.",
      "Some days or every day. The large hybrid trial tested two days a week. The Indian and Japanese studies looked at the pandemic, when many people were at home all the time.",
      "Kind of work. As general background, call centre staff work mostly alone and their output is easy to count. The Indian staff were skilled professionals, and lost time to meetings and coordination.",
      "How productivity was measured. The hybrid trial and the Indian study used company records. The study of four Japanese firms used surveys, and so did the one from Bangladesh, with only 100 people found through social media.",
      "Not all separate. The two Chinese trials, in 2014 and 2024 papers, share two authors, Nicholas Bloom and James Liang, so they may not be fully independent of each other.",
      "Learning. In Japan, productivity at home rose by more than 10 percentage points in a year, partly because people got better at it and partly because those it suited kept doing it.",
    ],
    unknown: [
      "Whether the hybrid result holds in other companies, countries and kinds of work.",
      "What fully remote work does over many years, now that it is a choice and not an emergency.",
      "What happens to new ideas and to training new staff. Most of the results quoted here are about output. In a study of over 48,000 staff at an Indian firm, the quality of ideas fell during home working.",
    ],
    records: ["QTAQBQZW"],
  },
  {
    slug: "social-media-break-mental-health", library: "social-media-teen-mental-health",
    question: "Does taking a break from social media help your mental health?",
    answer: "A break from social media sometimes helps, in the short term. In several trials, mostly with young adults, one to three weeks with less of it eased symptoms of depression or improved well-being. But a 2026 paper with four studies could not repeat a well-known result, and many people broke the limits. None of these studies focused on young teenagers.",
    published: "2027-01-01", updated: "2027-01-01",
    numbers: [
      { wid: "W2899535553", value: "143 undergraduates", what: "US students told to limit three apps to 10 minutes each a day, or not, for three weeks. The limited group felt less lonely and less depressed. Anxiety and fear of missing out fell in both groups." },
      { wid: "W4395011842", value: "220 youth aged 17–25 years", what: "Young people with emotional distress, in a three-week trial of one hour a day. Depression and anxiety fell more in the limited group." },
      { wid: "W2549950368", value: "1,095 participants", what: "People in Denmark who left Facebook for a week, or did not. Life satisfaction rose in those who left." },
      { wid: "W7238754392", value: "close to 95% of participants still failed to adhere", what: "Young adults in the last of the four 2026 studies, even with daily reminders to keep to their limit." },
    ],
    asked: [
      { q: "How long does a break need to be?", a: "Nobody knows yet. The studies here lasted one to three weeks, and most did not check what happened afterwards. None of them compared different lengths." },
      { q: "Is cutting down better than quitting?", a: "The studies here do not compare the two. Some asked people to stop for a week, others to keep to 30 minutes or an hour a day. Both kinds have found benefits, and limits are hard to keep to." },
      { q: "Could people feel better only because they expect to?", a: "It is possible. People in these studies knew whether they were cutting down, and most results come from their own answers. That makes it hard to rule out." },
    ],
    discuss: [
      "People in these trials know which group they are in. How could that change their answers?",
      "Most people did not keep to the limit in one study. Does that mean the idea failed, or the test did?",
      "The people tested were mostly students and young adults. Would you expect the same in 13-year-olds? Why?",
      "Plan a week-long test on yourself. What would you measure, and what could mislead you?",
    ],
    sides: [
      { says: "Cutting down helped, or went with feeling better", papers: [
        { wid: "W2899535553", quote: "The limited use group showed significant reductions in loneliness and depression over three weeks compared to the control group." },
        { wid: "W4395011842", quote: "Compared to the control group, the intervention group showed significantly greater reductions in symptoms of depression, anxiety, and FoMO, and greater increases in sleep." },
        { wid: "W2549950368", quote: "taking a break from Facebook has positive effects on the two dimensions of well-being: our life satisfaction increases and our emotions become more positive" },
        { wid: "W4396501375", quote: "participants in the break condition reported higher body satisfaction and higher state self-esteem" },
        { wid: "W4416591153", quote: "reducing social media use for 1 week was associated with reductions in symptoms of depression, anxiety, and insomnia" }] },
      { says: "It did not help, or could not be repeated", papers: [
        { wid: "W7238754392", quote: "instructing young adults to limit social media use to 30 min or 60 min a day did not enhance well-being compared with young adults using it as usual" }] },
      { says: "A dispute about pooling the trials", papers: [
        { wid: "W4409639536", quote: "this article does not constitute a valid meta-analysis and should not be used to inform scientific, public, or legal debates on social media and adolescent mental health" }] },
    ],
    differ: [
      "Who took part. The trial of 220 people chose young people who were already distressed. Most of the others tested students or young adults in general. People who feel worse may have more to gain.",
      "Whether people did it. In the 2026 studies many people went over their limit, and in the last one close to 95% did. A limit that is not kept can’t show what less social media does.",
      "With or without a comparison group. In the 2025 detox study people chose whether to take the break, and nobody was assigned to carry on as usual. Its results are weaker evidence than a trial.",
      "What was asked of people. Stopping Facebook for a week in 2015 is not the same as limiting three apps to 10 minutes each, or all social media on a phone to an hour.",
      "The dispute. A 2024 review by Christopher Ferguson pooled such experiments and concluded that they undermine the claim that less social media would help. The commentary quoted here says the review mixed things that don’t belong together. Our library does not hold the review itself, so its side is given here only in the words of its critics, Zachary Rausch and Jonathan Haidt.",
    ],
    unknown: [
      "Whether any benefit lasts after the break ends. In a 2025 trial of cutting smartphone time to two hours a day, screen time was climbing back to its old level six weeks later.",
      "What a break does for children and younger teenagers. None of the trials quoted here focused on them.",
      "Who gains. In the Danish study, heavy users and people who envied others on Facebook gained more.",
    ],
    records: ["QGK5AKKN"],
  },
  {
    slug: "ageing-stereotypes-memory", library: "stereotype-threat",
    question: "Do negative stereotypes about ageing make memory worse?",
    answer: "Reminders of negative stereotypes about ageing can lower memory scores in experiments. Older people who are reminded that memory fails with age do somewhat worse, on average, on some memory tests given soon afterwards, a 2017 review found. The effect is small to medium. Studies disagree on why it happens, and none shows that stereotypes cause lasting memory loss.",
    published: "2027-01-01", updated: "2027-01-01",
    numbers: [
      { wid: "W2736458983", value: "d = 0.373", what: "Average drop in memory for events and word lists, pooled from 23 groups of older people." },
      { wid: "W2736458983", value: "d = 0.253", what: "Average drop in working memory, which holds things in mind for a moment. 15 groups." },
      { wid: "W2135485953", value: "d = .28", what: "Average drop across thinking and physical tasks. 82 results, 3,882 older people." },
      { wid: "W2119375441", value: "99 seniors", what: "Older people tested on recall, reaction time, grip, walking and more. Their performance did not drop." },
    ],
    asked: [
      { q: "Does it matter how the stereotype is brought up?", a: "Yes, in the reviews. A 2015 review found a larger effect from raising a stereotype than from stating facts about ageing. A 2017 review found that open reminders affected memory for events, and subtle ones affected working memory." },
      { q: "Could this affect a memory check at the doctor’s?", a: "Possibly. In a study of 80 healthy older people, 40% scored low enough on two short screening tests to be flagged after a reminder, against 10% when the threat was reduced. In another, of 72 people, only those who worried about dementia did worse, and not on memory." },
      { q: "Does a reminder always make memory less accurate?", a: "No. In one 2013 study, older people who were reminded of the stereotype remembered less, but also made fewer false memories. Another study, from 2015, also found fewer false memories, but a third found more." },
    ],
    discuss: [
      "How might worrying about your memory make a memory test harder?",
      "Studies that find nothing are published less often. How could that affect the average effect in a review?",
      "One study found fewer false memories after a reminder and another found more. What differences between them would you look for?",
      "How would you give an older person a memory test without bringing the stereotype to mind?",
    ],
    sides: [
      { says: "Reminders lower performance", papers: [
        { wid: "W2480635747", quote: "Stereotype threat significantly impaired older adults' performance on both tests" },
        { wid: "W2736458983", quote: "Analyses revealed a reliable effect of ST on both older adults' episodic (d = 0.373) and working memory performance (d = 0.253)." },
        { wid: "W2135485953", quote: "The analysis revealed a significant small-to-medium effect of ABST (d = .28) and important moderators of the effect size." },
        { wid: "W2150356148", quote: "stereotype threat consumes working memory resources in older adults" },
        { wid: "W2066640426", quote: "the threat specifically increased false memory rates, particularly for neutral items compared to positive and negative ones" }] },
      { says: "No drop, a mixed result, or only in some people and tasks", papers: [
        { wid: "W2774763685", quote: "stereotype threat (high vs. low threat) did not affect the dependent variables" },
        { wid: "W2119375441", quote: "While seniors were affected by the stereotype intervention, they suffered no performance decrements on the main dependent measures." },
        { wid: "W2602986045", quote: "However, ST had no effect on memory and attention performance." },
        { wid: "W2007861205", quote: "stereotype threat can decrease older adults' false memories, albeit at the cost of fewer veridical memories, as well" }] },
      { says: "A different explanation in older people", papers: [
        { wid: "W2575548340", quote: "stereotype threat does not seem to reduce older adults' executive-control resources" },
        { wid: "W2132411735", quote: "Age differences emerged when examining the availability of working memory resources under threat, with young adults showing decrements, whereas older adults did not." }] },
    ],
    differ: [
      "Why it happens. One account says that worry takes up working memory. Another says that older people become careful: they try to avoid mistakes, which makes them slower and makes them recall less. The studies quoted here support both.",
      "Which test. In the 2017 review the effect was clear for recalling things freely and straight away, but not for recognising them or after a delay.",
      "How the stereotype was brought up. Some studies tell people outright that memory falls with age. Others only hint at it, and the 2017 review found that this changes the result. The 2015 review found that stereotypes do more than facts.",
      "Size. The single studies are small where their size is given, with about 70 to 100 people. The reviews pool many of them, including some that were never published.",
      "Who took part. One study found effects only in people who were fairly or very worried about getting Alzheimer’s disease.",
    ],
    unknown: [
      "Whether brief reminders in an experiment say much about living with such stereotypes for years.",
      "Whether the average effect would hold in a large study with its plan fixed in advance. None of the papers quoted here says that it was one.",
      "Why some older people are not affected.",
    ],
    records: ["Q6EHLLR7", "QWTOQ7XU", "QII65DRP"],
  },
  {
    slug: "do-ai-chatbots-know-when-they-are-wrong", library: "llm-calibration",
    question: "Do AI chatbots know when they are wrong?",
    answer: "AI chatbots do not reliably know when they are wrong. Tests of the language models behind them find that they are often too sure. In one test, ranges meant to hold the right answer 99% of the time held it 65% of the time. Larger models do better in some tests, and researchers have methods that catch some errors.",
    published: "2027-01-01", updated: "2027-01-01",
    numbers: [
      { wid: "W4400047099", value: "at least 58% of the time", what: "How often ChatGPT 4 and other public models gave answers that did not match the legal facts, in a 2024 study." },
      { wid: "W7166176728", value: "worst: 0.127", what: "Average gap between how sure the worst of six models said it was and how often it was right, on medical questions. For the best it was 0.06. Zero would be perfect." },
      { wid: "W4406603696", value: "57 subjects and seven LLMs", what: "Models grew more sure when they reasoned first, and more so when their answer was wrong." },
      { wid: "W4389518784", value: "19.5% user queries", what: "Share of questions where ChatGPT made up something that could not be checked, in a 2023 test on chosen topics." },
    ],
    asked: [
      { q: "Should you trust a chatbot that sounds sure?", a: "Sounding sure is a poor guide. In experiments, people tended to overestimate how accurate the answers were, and longer explanations made them more confident even when the answers were no better." },
      { q: "Can chatbots be taught to say “I don’t know”?", a: "To some degree. A 2023 study trained models to decline questions beyond what they had learned, and they got better at it, also on new kinds of questions. That was in tests, not in daily use." },
      { q: "Why do chatbots make things up?", a: "One 2024 paper argues from mathematics that some of it is built in: a model that predicts text well must sometimes invent facts that appeared only once in its training. It says that later training may reduce this, and that the argument does not cover facts that appear more than once." },
    ],
    discuss: [
      "What is the difference between being right and knowing how likely you are to be right?",
      "Why might a longer explanation make people trust an answer more?",
      "These models change quickly. How long does a test of one model stay useful?",
      "If a chatbot said “I am 70% sure”, how could you check whether that number means anything?",
    ],
    sides: [
      { says: "Too sure of themselves, or bad at spotting their own errors", papers: [
        { wid: "W4400047099", quote: "LLMs hallucinate at least 58% of the time, struggle to predict their own hallucinations, and often uncritically accept users’ incorrect legal assumptions" },
        { wid: "W4415914353", quote: "LLMs exhibit overconfidence" },
        { wid: "W4406603696", quote: "models are systematically more confident when providing reasoning before answering, and that this confidence increase is larger when the selected answer is incorrect than when it is correct" },
        { wid: "W4290994954", quote: "We find that these models are poorly calibrated, yet we show that likelihood of correctness can accurately be predicted." },
        { wid: "W4389518784", quote: "existing LLMs face great challenges in recognizing the hallucinations in texts" }] },
      { says: "It can be measured, and made better", papers: [
        { wid: "W4281690148", quote: "model performance and calibration both improve with scale, but are poor in absolute terms" },
        { wid: "W7166176728", quote: "larger models exhibit improved \"self-knowledge\", but uneven overconfidence persists" },
        { wid: "W4388787841", quote: "R-Tuning effectively improves a model's ability to answer known questions and refrain from answering unknown questions" },
        { wid: "W4399803256", quote: "By detecting when a prompt is likely to produce a confabulation, our method helps users understand when they must take extra care with LLMs" }] },
      { says: "Some errors may be built in", papers: [
        { wid: "W4399521940", quote: "hallucinations must occur at a certain rate for language models that satisfy a statistical calibration condition appropriate for generative language models" }] },
      { says: "People misjudge them too", papers: [
        { wid: "W4406679533", quote: "users tend to overestimate the accuracy of LLM responses when provided with default explanations" }] },
    ],
    differ: [
      "What “sure” means. Some studies read the model’s own inner probabilities. Others ask it to say how sure it is, or look at the wording of its answer. These can give different answers: in a 2024 medical study, comparing several answers from a model worked better than asking how sure it was.",
      "Which model and when. The papers run from 2022 to 2026 and test different models. The 2022 paper is about older chat systems. A result for one may not hold for the next.",
      "Which questions. Estimating numbers, medical multiple choice and open questions are different tasks. In the medical test, the gap was about three times as large in the worst field as in the best.",
      "A claim from mathematics and a test are different kinds of evidence. The 2024 paper on built-in errors proves something about an idealised model. It does not measure a product.",
      "Two of the papers quoted here, the 99% test and the study on saying “I don’t know”, are recorded in our library as preprints, which may not have been through a journal’s review.",
    ],
    unknown: [
      "Whether warnings about uncertainty help people in daily use. In experiments, explanations that matched the model’s own confidence helped people judge the answers better.",
      "How well today’s chatbots do. Tests are often out of date by the time they are published.",
      "Whether a method that catches errors on test questions catches the ones that matter most, such as in medicine or law.",
    ],
    records: ["QSQL4V47", "QU2HKWRG", "QQ47S6RM"],
  },
];

export const topicsOfRecord = (qid: string): Topic[] => TOPICS.filter((t) => t.records.includes(qid));
