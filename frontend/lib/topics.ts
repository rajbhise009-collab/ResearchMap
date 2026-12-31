// Topic pages (/topics/<slug>/): one question people search for, and what the papers in the library found on it. The words
// under "Our summary" are ours, written with AI from the papers named here (their abstracts, and the full text where we hold
// it). Quotes are the papers' own words, exactly as in the stored abstracts (backend/tests/api/test_topics.py checks every
// one). Titles, years, links and each record's status are read from the data when the site is built, never typed here.
export interface TopicPaper { wid: string; quote: string }
export interface TopicSide { says: string; papers: TopicPaper[] }
export interface Topic {
  slug: string; library: string; question: string;
  /** the short answer, also the page's search snippet */
  answer: string;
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
    answer: "Many studies link them, but not all do. A 2021 review put heart disease deaths 66% higher, and all cardiovascular deaths 50% higher, in people who eat the most. Both figures seem to lean heavily on one US study. For cardiovascular deaths, a UK study of 126,842 people also found a link, and a study of 114,064 US health workers did not. All of them only observed people, so they cannot show cause.",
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
    answer: "Heavier drinking is linked to a higher risk of death. For light and moderate drinking, studies disagree. Many, including one of 918,529 US adults, saw lower death rates than in people who do not drink. A large review that corrected for unfair comparisons found no significant benefit, and genetic evidence from men in China found no protection.",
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
    answer: "Heavy drinking is linked to more colorectal cancer. For light and moderate drinking, large studies disagree, and the differences are small. A study of 23 million Koreans and a review of 139 studies of alcohol and cancer link even light drinking to a higher risk, though in the Korean study the rise was in men, not women. An analysis pooling 16 studies found slightly lower odds at up to two drinks a day. None of these studies can prove cause.",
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
    answer: "Cutting it seems to lower the combined risk of heart and blood-vessel events, but the effect on heart disease alone is less clear. A Cochrane review found 17% fewer cardiovascular events with less saturated fat (12 trials, 53,758 people), and little or no effect on deaths. Reviews of trials disagree about heart disease itself, and what people eat instead may matter.",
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
    answer: "With the short tasks most studies use, the effect looks tiny or absent. Three projects run in many labs to test it, with 2,141, 1,775 and 3,531 people, found effects of 0.04, 0.10 and 0.06, and just the 0.10 was statistically significant. A 2025 project used a harder task of 30 to 40 minutes with 2,078 people and found 0.31 to 0.35. We found no separate repeat of that in our library.",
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
    answer: "The evidence for a supply that runs out is weak and disputed. Early papers proposed one, perhaps blood glucose. A 2015 set of meta-analyses challenged the idea, though supporters reject that analysis. Three large projects run in many labs found little or no drop in self-control after a short tiring task. A 2025 project found a drop after a long one, but tiring is not proof that a supply ran out.",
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
    answer: "For school grades, very little on average. A 2022 review of 63 studies (97,672 students) found a tiny effect that was no longer significant after correcting for possible unpublished results. Some large US trials do find gains for lower-achieving students: about 0.1 of a grade point in a national trial, and 2.8 percentage points where teachers gave the lessons. Large trials in Argentina and Indonesia found no gain in achievement or exam scores.",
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
    answer: "It has not been shown here. Large reviews mostly find a very small link between time on social media and symptoms such as anxiety and depression. Others range from a clearer link, above all in girls, to no support for harm, and a link does not show which causes which. Experiments that cut use disagree, and most of those here tested undergraduates or young adults, not younger teens.",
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
    answer: "It has not been shown. Young people with more screen time do report more anxiety: a 2026 review pooling 17 studies of ages 6 to 19 found 40% higher odds. But most of that evidence measures both at the same moment. Studies that follow young people over time find a small link or none, and a 2021 review of 35 of them found a small link with later depression but not enough evidence of one with anxiety.",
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
    answer: "If it is, it looks small in real tests. Early experiments found that reminders of a stereotype lowered scores for Black students on a verbal test and for girls and women in maths, and pooled analyses from 2008 and 2009 support an effect. A registered study of 2,064 Dutch students found no effect on girls, and a 2019 review puts the effect in real testing between negligible and small. This page is mainly about those groups, not older people or immigrants.",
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
];

export const topicsOfRecord = (qid: string): Topic[] => TOPICS.filter((t) => t.records.includes(qid));
