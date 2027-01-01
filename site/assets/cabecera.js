/* Cabecera común del sitio — Gramáticas Pāḷi en español
   FUENTE, no salida, como pali.css y pali.js. El marcado sale de
   herramientas/cabecera.py; los datos de «Ir a §», de assets/secciones.json,
   que escribe herramientas/generar_secciones.py.

   La barra no tiene mecanismo propio de idioma ni de tema: pulsa los mandos
   que cada página ya tenía (siguen en el DOM, ocultos). Qué mando es el de
   cada página lo dicen los data-* de <header class="cab">. Así se conservan
   las dos URL de los capítulos y su redirección, los conmutadores de las
   páginas de una sola URL y las claves pali_lang y pali_dark. */
(function () {
  'use strict';
  var cab = document.getElementById('cab');
  if (!cab) return;
  var html = document.documentElement;
  var D = cab.dataset;
  var TEXTOS = {};
  try { TEXTOS = JSON.parse(D.textos || '{}'); } catch (e) {}

  /* La raíz del sitio, sacada de la dirección de este mismo guion: vale en
     el dominio, en /index.html y en una copia local. */
  var BASE = (function () {
    var s = document.currentScript && document.currentScript.src;
    if (s) return s.replace(/assets\/cabecera\.js(\?.*)?$/, '');
    var a = document.createElement('a'); a.href = D.raiz || './';
    return a.href;
  })();

  function $(sel) { try { return sel ? document.querySelector(sel) : null; } catch (e) { return null; } }

  /* ── Idioma ─────────────────────────────────────────────────────── */
  function idioma() {
    var m = D.modoIdioma;
    if (m === 'enlace') return D.idioma === 'en' ? 'en' : 'es';
    if (m === 'solo-es') return 'es';
    if (document.body && document.body.classList.contains('en')) return 'en';
    return /^en\b/i.test(html.getAttribute('lang') || '') ? 'en' : 'es';
  }
  function t(clave) {
    var l = idioma();
    return (TEXTOS[l] && TEXTOS[l][clave]) || (TEXTOS.es && TEXTOS.es[clave]) || '';
  }

  function cambiarIdioma(destino, ev) {
    var m = D.modoIdioma, ctl = (D.ctlIdioma || '').split('|');
    if (m === 'solo-es' || destino === idioma()) { if (ev) ev.preventDefault(); return; }
    var boton = null;
    if (m === 'par') boton = $(destino === 'en' ? ctl[1] : ctl[0]);
    else boton = $(ctl[0]);
    if (boton) {
      if (ev) ev.preventDefault();
      boton.click();          /* el de la página: guarda pali_lang y, en los
                                 capítulos, lleva a la otra URL con el #ancla */
    }
    /* sin mando en la página, el enlace del segmento hace su trabajo */
  }

  /* ── Tema ───────────────────────────────────────────────────────── */
  function oscuro() {
    var modo = D.tema, a = html.getAttribute('data-theme');
    if (modo === 'clase') return !!(document.body && document.body.classList.contains('dark'));
    if (a === 'dark') return true;
    if (modo === 'medio' && a === null) {
      return !!(window.matchMedia && matchMedia('(prefers-color-scheme: dark)').matches);
    }
    return false;
  }

  /* ── Pintar lo que depende del estado de la página ──────────────── */
  var botonTema = cab.querySelector('.cab-tema');
  var ultimo = '';
  function pintar() {
    var l = idioma(), o = oscuro();
    var firma = l + (o ? '1' : '0');
    if (firma === ultimo) return;
    ultimo = firma;
    cab.setAttribute('data-idioma-actual', l);
    cab.querySelectorAll('[data-cab-t]').forEach(function (el) { el.textContent = t(el.getAttribute('data-cab-t')); });
    cab.querySelectorAll('[data-cab-aria]').forEach(function (el) { el.setAttribute('aria-label', t(el.getAttribute('data-cab-aria'))); });
    cab.querySelectorAll('[data-cab-ph]').forEach(function (el) { el.setAttribute('placeholder', t(el.getAttribute('data-cab-ph'))); });
    if (D.modoIdioma === 'alterna' || D.modoIdioma === 'par') {
      cab.querySelectorAll('.cab-seg').forEach(function (b) {
        var cur = b.getAttribute('data-l') === l;
        b.classList.toggle('cab-cur', cur);
        b.setAttribute('aria-pressed', cur ? 'true' : 'false');
      });
    }
    if (botonTema) botonTema.setAttribute('aria-pressed', o ? 'true' : 'false');
    document.querySelectorAll('form[data-ir-sutta] .ir-aviso, .cab-aviso').forEach(function (a) { a.hidden = true; });
  }

  cab.querySelectorAll('.cab-seg').forEach(function (s) {
    s.addEventListener('click', function (ev) { cambiarIdioma(s.getAttribute('data-l'), ev); });
  });
  if (botonTema) botonTema.addEventListener('click', function () {
    var ctl = $(D.ctlTema);
    if (ctl) ctl.click();
    pintar();
  });

  /* Las páginas cambian de lengua o de tema por su cuenta (y al cargar):
     la barra las sigue. */
  if (window.MutationObserver) {
    var mo = new MutationObserver(pintar);
    mo.observe(html, { attributes: true, attributeFilter: ['lang', 'data-theme', 'class'] });
    if (document.body) mo.observe(document.body, { attributes: true, attributeFilter: ['class'] });
  }
  if (window.matchMedia) {
    var mq = matchMedia('(prefers-color-scheme: dark)');
    if (mq.addEventListener) mq.addEventListener('change', pintar);
  }

  /* ── El ☰ del índice lateral de los recursos ─────────────────────
     Las páginas con índice (recursos.css) tienen tres ☰: #burger en la
     barra de mandos (el del teléfono), #sbclose en la esquina del índice y
     #volver-barra, que queda en su sitio al plegarlo. Su nombre y su
     aria-expanded dicen el estado REAL del índice, en la lengua de la
     página: «Mostrar el índice» si está cerrado, «Ocultar el índice» si
     está abierto. Se decide aquí, en un solo sitio, y no en cada página:
     el estado es html.sin-barra en pantalla ancha y .sidebar.open en la
     estrecha (el cajón), con el mismo corte que recursos.css (900 px). Lo
     que cada página hace al pulsar no cambia; esto sólo lo rotula, y corre
     después de su código porque lo despiertan los observadores. */
  var indice = document.getElementById('sidebar');
  var estrecha = window.matchMedia ? matchMedia('(max-width: 900px)') : null;
  /* Aquí y no en TEXTOS (cabecera.py): esos van en cada una de las 836
     páginas, y sólo las nueve con índice usan éstos. */
  var T_INDICE = {
    es: { mostrar: 'Mostrar el índice', ocultar: 'Ocultar el índice' },
    en: { mostrar: 'Show the index', ocultar: 'Hide the index' }
  };
  function rotularIndice() {
    var abierto = (estrecha && estrecha.matches)
      ? indice.classList.contains('open')
      : !html.classList.contains('sin-barra');
    var tx = T_INDICE[idioma()] || T_INDICE.es;
    var mostrar = tx.mostrar, ocultar = tx.ocultar;
    [['burger', abierto ? ocultar : mostrar], ['sbclose', ocultar],
     ['volver-barra', mostrar]].forEach(function (par) {
      var b = document.getElementById(par[0]);
      if (!b) return;
      if (b.getAttribute('aria-label') !== par[1]) b.setAttribute('aria-label', par[1]);
      if (par[0] === 'burger' && b.hasAttribute('title') && b.getAttribute('title') !== par[1]) b.setAttribute('title', par[1]);
      if (b.getAttribute('aria-expanded') !== String(abierto)) b.setAttribute('aria-expanded', String(abierto));
      if (!b.hasAttribute('aria-controls')) b.setAttribute('aria-controls', 'sidebar');
    });
  }
  if (indice && document.getElementById('burger')) {
    if (window.MutationObserver) {
      var moi = new MutationObserver(rotularIndice);
      moi.observe(html, { attributes: true, attributeFilter: ['lang', 'class'] });
      moi.observe(indice, { attributes: true, attributeFilter: ['class'] });
      if (document.body) moi.observe(document.body, { attributes: true, attributeFilter: ['class'] });
    }
    if (estrecha) {
      if (estrecha.addEventListener) estrecha.addEventListener('change', rotularIndice);
      else if (estrecha.addListener) estrecha.addListener(rotularIndice);
    }
    rotularIndice();
    window.addEventListener('load', rotularIndice);
  }

  /* ── Menú del teléfono ──────────────────────────────────────────── */
  var menu = cab.querySelector('.cab-menu');
  function abrir(si) {
    cab.classList.toggle('cab-abierta', si);
    if (menu) menu.setAttribute('aria-expanded', si ? 'true' : 'false');
  }
  if (menu) menu.addEventListener('click', function () { abrir(!cab.classList.contains('cab-abierta')); });
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape' && cab.classList.contains('cab-abierta')) { abrir(false); if (menu) menu.focus(); }
  });
  document.addEventListener('click', function (e) {
    if (cab.classList.contains('cab-abierta') && !cab.contains(e.target)) abrir(false);
  });

  /* ── Ir a § o buscar ─────────────────────────────────────────────────── */
  var SECCIONES = null, cargando = null;
  function cargar() {
    if (SECCIONES) return Promise.resolve(SECCIONES);
    if (cargando) return cargando;
    cargando = fetch(BASE + 'assets/secciones.json', { credentials: 'same-origin' })
      .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
      .then(function (d) { SECCIONES = d; return d; })
      .catch(function (e) { cargando = null; throw e; });
    return cargando;
  }

  /* El destino de un §, en UNA función. Desde la etapa 2 (2026-10-08) es la
     página del sutta, /s/N/ o /en/s/N/, que generar_hub.py escribe para
     cada § de secciones.json (y en inglés si el capítulo tiene edición
     inglesa). Un § que no está en el mapa no tiene destino. */
  function destinoSutta(n, l, datos) {
    var cap = datos && datos.secciones && datos.secciones[String(n)];
    if (!cap) return null;
    var info = datos.capitulos && datos.capitulos[cap];
    var en = l === 'en' && info && info.en;
    return BASE + (en ? 'en/' : '') + 's/' + n + '/';
  }

  /* Lo que no es un número va a la búsqueda en todo el sitio (etapa 4a,
     2026-10-08): /buscar/?q=… o /en/buscar/?q=…, que escribe
     generar_busqueda.py. El índice lo carga esa página, no ésta. */
  function destinoBusqueda(q, l) {
    return BASE + (l === 'en' ? 'en/' : '') + 'buscar/?q=' + encodeURIComponent(q);
  }

  function avisar(form, texto) {
    var a = form.querySelector('.cab-aviso, .ir-aviso');
    if (!a) return;
    a.textContent = texto;
    a.hidden = false;
  }

  var SADDANITI = {"suttas": ["1", "2", "3", "4", "5", "6", "7", "8", "8A", "9", "10", "11", "12", "13", "14", "15", "16", "17", "18", "19", "20", "21", "22", "23", "24", "25", "26", "27", "28", "29", "30", "31", "32", "33", "34", "35", "36", "37", "38", "39", "40", "41", "42", "43", "44", "45", "46", "47", "48", "49", "50", "51", "52", "53", "54", "55", "56", "57", "58", "59", "60", "61", "62", "63", "64", "65", "66", "67", "68", "69", "70", "71", "72", "73", "74", "75", "76", "77", "78", "79", "80", "81", "82", "83", "84", "85", "86", "87", "88", "89", "90", "91", "92", "93", "94", "95", "96", "97", "98", "99", "99A", "100", "101", "102", "103", "103A", "104", "105", "106", "107", "108", "109", "110", "111", "112", "113", "114", "115", "116", "117", "118", "119", "120", "121", "122", "123", "124", "125", "126", "127", "128", "129", "130", "131", "132", "133", "134", "135", "136", "137", "138", "139", "140", "141", "142", "143", "144", "145", "146", "147", "148", "149", "150", "151", "152", "153", "154", "155", "156", "157", "158", "159", "160", "161", "162", "163", "164", "165", "166", "167", "168", "169", "170", "171", "172", "173", "174", "175", "176", "177", "178", "179", "180", "181", "182", "183", "184", "185", "186", "187", "188", "189", "190", "191", "192", "193", "194", "195", "196", "197", "198", "199", "200", "201", "202", "203", "204", "205", "206", "207", "208", "209", "210", "211", "212", "213", "214", "215", "216", "217", "218", "219", "220", "221", "222", "223", "224", "225", "226", "227", "228", "229", "230", "231", "232", "233", "234", "235", "236", "237", "238", "239", "240", "241", "242", "243", "244", "245", "246", "247", "248", "249", "250", "251", "252", "253", "254", "255", "256", "257", "258", "259", "260", "261", "262", "263", "264", "265", "266", "267", "268", "269", "270", "271", "272", "273", "274", "275", "276", "277", "278", "279", "280", "281", "282", "283", "284", "285", "286", "287", "288", "289", "290", "291", "292", "293", "294", "295", "296", "297", "298", "299", "300", "301", "302", "303", "304", "305", "306", "307", "308", "309", "310", "311", "312", "313", "314", "315", "316", "317", "318", "319", "320", "321", "322", "323", "324", "325", "326", "327", "328", "329", "330", "331", "332", "333", "334", "335", "336", "337", "338", "339", "340", "341", "342", "343", "344", "345", "346", "347", "348", "349", "350", "351", "352", "353", "354", "355", "356", "357", "358", "359", "360", "361", "362", "363", "364", "365", "366", "367", "368", "369", "370", "371", "372", "373", "374", "375", "376", "377", "378", "379", "380", "381", "382", "383", "384", "385", "386", "387", "388", "389", "390", "391", "392", "393", "394", "395", "396", "397", "398", "399", "400", "401", "402", "403", "404", "405", "406", "407", "408", "409", "410", "411", "412", "413", "414", "415", "416", "417", "418", "419", "420", "421", "422", "423", "424", "425", "426", "427", "428", "429", "430", "431", "432", "433", "434", "435", "436", "437", "438", "439", "440", "441", "442", "443", "444", "445", "446", "447", "448", "449", "450", "451", "452", "453", "454", "455", "456", "457", "458", "459", "460", "461", "462", "463", "464", "465", "466", "467", "468", "469", "470", "471", "472", "473", "474", "475", "476", "477", "478", "479", "480", "481", "482", "483", "484", "485", "486", "487", "488", "489", "490", "491", "492", "493", "494", "495", "496", "497", "498", "499", "500", "501", "502", "503", "504", "505", "506", "507", "508", "509", "510", "511", "512", "513", "514", "515", "516", "517", "518", "519", "520", "521", "522", "523", "524", "525", "526", "527", "528", "529", "530", "531", "532", "533", "534", "535", "536", "537", "538", "539", "540", "541", "542", "543", "544", "545", "546", "547", "548", "549", "550", "551", "552", "553", "554", "555", "556", "557", "558", "559", "560", "561", "562", "563", "564", "565", "566", "567", "568", "569", "570", "571", "572", "573", "574", "575", "576", "577", "578", "579", "580", "581", "582", "583", "584", "585", "586", "587", "588", "589", "590", "591", "592", "593", "594", "595", "596", "597", "598", "599", "600", "601", "602", "603", "604", "605", "606", "607", "608", "609", "610", "611", "612", "613", "614", "615", "616", "617", "618", "619", "620", "621", "622", "623", "624", "625", "626", "627", "628", "629", "630", "631", "632", "633", "634", "635", "636", "637", "638", "639", "640", "641", "642", "643", "644", "645", "646", "647", "648", "649", "650", "651", "652", "653", "654", "655", "656", "657", "658", "659", "660", "661", "662", "663", "664", "665", "666", "667", "668", "669", "670", "671", "672", "673", "674", "675", "676", "677", "678", "679", "680", "681", "682", "683", "684", "685", "686", "687", "688", "689", "690", "691", "692", "693", "694", "695", "696", "697", "698", "699", "700", "701", "702", "703", "704", "705", "706", "707", "708", "709", "710", "711", "712", "713", "714", "715", "716", "717", "718", "719", "720", "721", "722", "723", "724", "725", "726", "727", "728", "729", "730", "731", "732", "733", "734", "735", "736", "737", "738", "739", "740", "741", "742", "743", "744", "745", "746", "747", "748", "749", "750", "751", "752", "753", "754", "755", "756", "757", "758", "759", "760", "761", "762", "763", "764", "765", "766", "767", "768", "769", "770", "771", "772", "773", "774", "775", "776", "777", "778", "779", "780", "781", "782", "783", "784", "785", "786", "787", "788", "789", "790", "791", "792", "793", "794", "795", "796", "797", "798", "799", "800", "801", "802", "803", "804", "805", "806", "807", "808", "809", "810", "811", "812", "813", "814", "815", "816", "817", "818", "819", "820", "821", "822", "823", "824", "825", "826", "827", "828", "829", "830", "831", "832", "833", "834", "835", "836", "837", "838", "839", "840", "841", "842", "843", "844", "845", "846", "847", "848", "849", "850", "851", "852", "853", "854", "855", "856", "857", "858", "859", "860", "861", "862", "863", "864", "865", "866", "867", "868", "869", "870", "871", "872", "873", "874", "875", "876", "877", "878", "879", "880", "881", "882", "883", "884", "885", "886", "887", "888", "889", "890", "891", "892", "893", "894", "895", "896", "897", "898", "899", "900", "901", "902", "903", "904", "905", "906", "907", "908", "909", "910", "911", "912", "913", "914", "915", "916", "917", "918", "919", "920", "921", "922", "923", "924", "925", "926", "927", "928", "929", "930", "931", "932", "933", "934", "935", "936", "937", "938", "939", "940", "941", "942", "943", "944", "945", "946", "947", "948", "949", "950", "951", "952", "953", "954", "955", "956", "957", "958", "959", "960", "961", "962", "963", "964", "965", "966", "967", "968", "969", "970", "971", "972", "973", "974", "975", "976", "977", "978", "979", "980", "981", "982", "983", "984", "985", "986", "987", "988", "989", "990", "991", "992", "993", "994", "995", "996", "997", "998", "999", "1000", "1001", "1002", "1003", "1004", "1005", "1006", "1007", "1008", "1009", "1010", "1011", "1012", "1013", "1014", "1015", "1016", "1017", "1018", "1019", "1020", "1021", "1022", "1023", "1024", "1025", "1026", "1027", "1028", "1029", "1030", "1031", "1032", "1033", "1034", "1035", "1036", "1037", "1038", "1039", "1040", "1041", "1042", "1043", "1044", "1045", "1046", "1047", "1048", "1049", "1050", "1051", "1052", "1053", "1054", "1055", "1056", "1057", "1058", "1059", "1060", "1061", "1062", "1063", "1064", "1065", "1066", "1067", "1068", "1069", "1070", "1071", "1072", "1073", "1074", "1075", "1076", "1077", "1078", "1079", "1080", "1081", "1082", "1083", "1084", "1085", "1086", "1087", "1088", "1089", "1090", "1091", "1092", "1093", "1094", "1095", "1096", "1097", "1098", "1099", "1100", "1101", "1102", "1103", "1104", "1105", "1106", "1107", "1108", "1109", "1110", "1111", "1112", "1113", "1114", "1115", "1116", "1117", "1118", "1119", "1120", "1121", "1122", "1123", "1124", "1125", "1126", "1127", "1128", "1129", "1130", "1131", "1132", "1133", "1134", "1135", "1136", "1137", "1138", "1139", "1140", "1141", "1142", "1143", "1144", "1145", "1146", "1147", "1148", "1149", "1150", "1151", "1152", "1153", "1154", "1155", "1156", "1157", "1158", "1159", "1160", "1161", "1162", "1163", "1164", "1165", "1166", "1167", "1168", "1169", "1170", "1171", "1172", "1173", "1174", "1175", "1176", "1177", "1178", "1179", "1180", "1181", "1182", "1183", "1184", "1185", "1186", "1187", "1188", "1189", "1190", "1191", "1192", "1193", "1194", "1195", "1196", "1197", "1198", "1199", "1200", "1201", "1202", "1203", "1204", "1205", "1206", "1207", "1208", "1209", "1210", "1211", "1212", "1213", "1214", "1215", "1216", "1217", "1218", "1219", "1220", "1221", "1222", "1223", "1224", "1225", "1226", "1227", "1228", "1229", "1230", "1231", "1232", "1233", "1234", "1235", "1236", "1237", "1238", "1239", "1240", "1241", "1242", "1243", "1244", "1245", "1246", "1247", "1248", "1249", "1250", "1251", "1252", "1253", "1254", "1255", "1256", "1257", "1258", "1259", "1260", "1261", "1262", "1263", "1264", "1265", "1266", "1267", "1268", "1269", "1270", "1271", "1272", "1273", "1274", "1275", "1276", "1277", "1278", "1279", "1280", "1281", "1282", "1283", "1284", "1285", "1286", "1287", "1288", "1289", "1290", "1291", "1292", "1293", "1294", "1295", "1296", "1297", "1298", "1299", "1300", "1301", "1302", "1303", "1304", "1305", "1306", "1307", "1308", "1309", "1310", "1311", "1312", "1313", "1314", "1315", "1316", "1317", "1318", "1319", "1320", "1321", "1322", "1323", "1324", "1325", "1326", "1327", "1328", "1329", "1330", "1331", "1332", "1333", "1334", "1335", "1336", "1337", "1338", "1339", "1340", "1341", "1342", "1343", "1344", "1345", "1346", "1347"], "ultimo": 1347, "en": true};

  function ir(form) {
    var input = form.querySelector('input');
    var crudo = (input && input.value || '').replace(/\s+/g, ' ').trim();
    var v = crudo.replace(/[§\s.]/g, '');
    if (!v) { input && input.focus(); return; }
    /* «sad 72»: la página de ese sutta de Saddanīti; si aún no está
       traducido, su línea del índice de la Suttamālā. */
    var ms = crudo.normalize('NFD').replace(/[\u0300-\u036f]/g, '')
      .match(/^sad(?:d(?:aniti)?)?\.?\s*§?\s*0*(\d+)\s*([a-z]?)$/i);
    if (ms) {
      var ns = ms[1] + ms[2].toUpperCase();
      if (SADDANITI.suttas.indexOf(ns) >= 0) {
        abrir(false);
        location.href = BASE + (SADDANITI.en && idioma() === 'en' ? 'en/' : '') +
          'saddaniti/s/' + ns.toLowerCase() + '/';
      } else if (!ms[2] && +ns >= 1 && +ns <= SADDANITI.ultimo) {
        abrir(false);
        location.href = BASE + 'saddaniti/suttamala/#s' + ns;
      } else avisar(form, t('no_publicado').replace('{n}', ns));
      return;
    }
    if (!/^\d+$/.test(v)) {
      abrir(false);
      location.href = destinoBusqueda(crudo, idioma());
      return;
    }
    var n = parseInt(v, 10);
    cargar().then(function (datos) {
      var url = destinoSutta(n, idioma(), datos);
      if (!url) { avisar(form, t('no_publicado').replace('{n}', n)); return; }
      var aqui = location.href.split('#')[0].split('?')[0].replace(/index\.html$/, '');
      abrir(false);
      if (aqui === url) {
        /* ya está en la página de ese sutta: arriba */
        window.scrollTo(0, 0);
        form.querySelector('input').value = '';
      } else {
        location.href = url;
      }
    }, function () { avisar(form, t('sin_indice')); });
  }

  document.querySelectorAll('form[data-ir-sutta]').forEach(function (form) {
    form.addEventListener('submit', function (e) { e.preventDefault(); ir(form); });
    var input = form.querySelector('input');
    if (input) {
      input.addEventListener('focus', function () { cargar().catch(function () {}); }, { once: true });
      input.addEventListener('input', function () {
        var a = form.querySelector('.cab-aviso, .ir-aviso'); if (a) a.hidden = true;
      });
    }
  });

  pintar();
  /* Las páginas que ponen su lengua o su tema en su propio guion final
     (después de éste) quedan recogidas por el observador; por si alguna lo
     hace sin tocar atributos, una pasada más al terminar de cargar. */
  window.addEventListener('load', pintar);
})();
