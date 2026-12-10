/*
 * 画面上压的字：中文、西语、英语三份（剧本第 3 节分镜表和 3.1）。场景按地址里的 ?text=zh|es|en 取哪一份。
 * 西语是草稿，要请西语母语者看过才能用（剧本第 7 节第 17 条）；找到人之前英→西版只出英语字那一套。
 * 中文版不用「最快」「最准」「第一」这类绝对化用语。标语西语版也用 Catch every line.（第 7 节第 19 条）。
 */
window.TEXT = {
  zh: {
    a1: '英文会议，手机放旁边。',
    badge: '真机实录，未加速',
    a3: '话音刚落，字幕就到。',
    a4: '翻译紧跟在每一句下面。',
    b3: '把手机放在电脑旁边，点「开始」。',
    b5: '只出字幕和翻译，不提示答案。',
    b6: '面试：每个问题都跟得上。',
    b7: '60 种语言',
    b7badge: '同一句话，每种语言各识别一次，剪在一起',
    b7auto: '不用先选，自动认出来',          // 第五版 B 版「60 种语言」卡片加的一行（script-v5.md 2.5）
    b8: ['人名、术语先加上', '锁屏后继续', '导出，带时间戳'],
    tagline: '每一句，都跟得上。',
    small: '不用注册 · 需要 iOS 18 或更高版本',      // 不写免费额度（负责人 2026-12-10：额度以后可能变）
    feature: 'iPhone 实时翻译和字幕 · 面对面双向翻译',     // 片尾功能行（第五版第 3 节）
    aiVoice: '片中人声均为 AI 合成配音。手机读出的声音为示意，App 里用的是 iPhone 自带的系统语音。',   // 片尾小字 2（第五版第 3 节）；只在有声版出（&audio=1）
    badgeFile: 'app-store-zh-Hans.svg',
    lane: { speech: '她在说', caps: '手机上', source: '英文字幕', target: '中文翻译', end: '说完', sec: '秒' },
    placeholder: '占位，非真实速度',
    placeholderSub: '不能拿去发布',
  },
  es: {
    a1: 'En una reunión en inglés, deja tu iPhone al lado.',
    badge: 'Grabado en un iPhone real. Sin acelerar.',
    a3: 'Termina de hablar. Los subtítulos ya están.',
    a4: 'La traducción aparece justo debajo de cada frase.',
    b3: 'Pon tu iPhone junto a la computadora. Toca Start.',
    b5: 'Solo subtítulos y traducción. No sugiere respuestas.',
    b6: 'Entrevistas: sigue cada pregunta.',
    b7: '60 idiomas',
    b7badge: 'La misma frase, reconocida una vez por idioma. Editado.',
    b7auto: 'Sin elegir antes: reconoce el idioma solo.',
    b8: ['Añade nombres y términos', 'Sigue con la pantalla bloqueada', 'Exporta con marcas de tiempo'],
    tagline: 'Catch every line.',
    small: '3 minutos gratis al día · Sin cuenta · Requiere iOS 18 o posterior',   // 第五版第 3 节
    feature: 'Traducción y subtítulos en vivo en iPhone · Cara a cara, en los dos sentidos',
    aiVoice: 'Todas las voces de este video están generadas con IA. La voz del teléfono es ilustrativa; la app usa la voz del sistema del iPhone.',
    badgeFile: 'app-store-en.svg',   // 仓库里没有西语徽章，先用英文的（剧本：只用 website/static/badges/ 里已有的）
    lane: { speech: 'Habla', caps: 'En el iPhone', source: 'Subtítulos', target: 'Traducción', end: 'Termina', sec: 's' },
    placeholder: 'Provisional · velocidad no real',     // 占位标记（2026-12-06 起各语言版写自己的话；西语草稿）
    placeholderSub: 'No publicar',
  },
  en: {
    a1: 'In an English meeting, set your iPhone beside you.',
    badge: 'Real iPhone recording. Not sped up.',
    a3: 'She stops talking. The captions are there.',
    a4: 'The translation follows right under each line.',
    b3: 'Set your iPhone next to your computer. Tap Start.',
    b5: "Captions and translation only. It doesn't suggest answers.",
    b6: 'Interviews: keep up with every question.',
    b7: '60 languages',
    b7badge: 'Same sentence, recognized once per language. Edited together.',
    b7auto: 'No need to pick first. It recognizes the language.',
    b8: ['Add names and terms', 'Keeps going when the screen locks', 'Export with timestamps'],
    tagline: 'Catch every line.',
    small: 'No account · Requires iOS 18 or later',   // 第五版第 3 节
    feature: 'Live translation and captions on iPhone · Face to Face, both ways',
    aiVoice: "All voices in this film are AI-generated. The phone's voice is illustrative; the app uses the iPhone's built-in system voice.",
    badgeFile: 'app-store-en.svg',
    lane: { speech: 'Speaking', caps: 'On iPhone', source: 'Captions', target: 'Translation', end: 'Stops', sec: 's' },
    placeholder: 'Placeholder · not real speed',
    placeholderSub: 'Do not publish',
  },
};

/* 第五版（docs/marketing/video/script-v5.md 2.4）画面上的字：章节标签 ch1、ch2（字上面的小标签，就是 App「你想做什么？」卡片的两行标题），
   开会 T1～T4、T8，餐厅·面对面 T5～T7、T9、T10。西语是草稿，待母语者看。占位阶段不说速度（第四版的 T2「她说得很快」、时间条、角标 K 都不出）。
   3d/tools/overlay.html 用。 */
window.TEXT_V5 = {
  zh: { ch1: '字幕 · 听别人说', ch2: '面对面 · 和面前的人对话',
        t1: '英文会议，手机立在屏幕前。', t2: '对方说的每一句，都变成字幕，翻成你的语言。', t3: '译文是大字，原文是下面的小字。',
        t4: '问到你了。你看懂了。', t8: '手机不出声。回答，你自己来。',
        t5: '和说别的语言的人对话？在顶部切到面对面。', t6: '各说各的语言。对方直接说，你看字幕。', t7: '按住说话条，说完松手。',
        t9: 'iPhone 用对方的语言读出来。', t10: '对方的回答，显示成你的字幕。', k: '真机实录，未加速' },
  en: { ch1: 'Captions · Listen to others', ch2: 'Face to Face · Talk with someone in front of you',
        t1: 'In an English meeting, stand your iPhone in front of the screen.', t2: 'What she says shows up as captions, translated into your language.',
        t3: 'The translation in large text, the original in small text underneath.', t4: 'Your turn. You caught the question.',
        t8: 'The phone stays silent. You answer yourself.',
        t5: 'Talking with someone in another language? Switch to Face to Face at the top.', t6: 'Each of you speaks your own language. They just talk; you read.',
        t7: 'Hold the bar, speak and let go.', t9: 'Your iPhone says it in their language.', t10: 'Their reply appears as captions in yours.',
        k: 'Real iPhone recording. Not sped up.' },
  es: { ch1: 'Subtítulos · Escuchar a otros', ch2: 'Cara a cara · Hablar con alguien frente a ti',
        t1: 'En una reunión en inglés, pon tu iPhone delante de la pantalla.', t2: 'Lo que dice aparece como subtítulos, traducido a tu idioma.',
        t3: 'La traducción en letra grande, el original en pequeño debajo.', t4: 'Te toca. Entendiste la pregunta.',
        t8: 'El teléfono no emite sonido. Respondes tú.',
        t5: '¿Vas a hablar con alguien en otro idioma? Cambia a Cara a cara arriba.', t6: 'Cada uno habla su idioma. La otra persona solo habla; tú lees.',
        t7: 'Mantén pulsada la barra, habla y suelta.', t9: 'Tu iPhone lo dice en su idioma.', t10: 'Su respuesta aparece como subtítulos en el tuyo.',
        k: 'Grabado en un iPhone real. Sin acelerar.' },
};
