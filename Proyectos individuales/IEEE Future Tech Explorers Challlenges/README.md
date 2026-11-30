# NetExplorers

Aplicación web interactiva de 10 niveles diseñada para explicar conceptos básicos de redes de computadoras e infraestructura de internet a niños de 5 a 9 años. El proyecto fue desarrollado para el **Future Tech Explorers Challenge** de IEEE, competencia internacional con más de 470 propuestas de 39 países enfocada en acercar áreas tecnológicas a público infantil y juvenil.

Demo en línea: https://net-explorers.vercel.app/

---

## 1. Descripción del Proyecto

NetExplorers plantea un entorno de rompecabezas donde el usuario asume el rol de constructor de redes. En cada nivel debe ensamblar y orientar distintos elementos de conexión (cables de red, routers, conexiones inalámbricas y componentes de protección) para establecer una ruta física funcional entre un punto de origen y un destino.

Una vez que la conexión cumple con la topología esperada, el sistema valida el circuito y ejecuta una animación en tiempo real que muestra el desplazamiento de los paquetes de datos a través del recorrido construido.

### Enfoque pedagógico

- **Representación tangible de la red:** Muestra que el envío de información requiere infraestructura física continua (cables, nodos y enrutadores) y no ocurre de forma abstracta.
- **Aprendizaje por iteración:** El jugador puede rotar piezas, arrastrar componentes faltantes y probar la conexión sin penalizaciones. Si la ruta está incompleta o mal orientada, el paquete no avanza y el nivel permanece abierto hasta corregir el circuito.
- **Retroalimentación visual y sonora:** Los conductores cambian de estado al energizarse y se incluyen efectos de sonido para confirmar acciones y validar el paso de datos.

---

## 2. Estructura de Niveles

El juego consta de 10 niveles progresivos. El avance se almacena localmente en el navegador mediante `localStorage` (`netexplorers_unlocked_level`), desbloqueando cada etapa conforme se completa la anterior:

| Nivel | Título | Concepto abordado |
| :--- | :--- | :--- |
| 1 | Connect the Computer | Conexión básica punto a punto entre una computadora y un router mediante cables rectos y curvos. |
| 2 | Reach the Internet | Suministro de energía a dispositivos periféricos y enlace inalámbrico (Wi-Fi). |
| 3 | The Whole Family | Distribución de red local para múltiples dispositivos dentro de un mismo entorno. |
| 4 | Cables vs WiFi | Comparación entre enlaces cableados y transmisión inalámbrica. |
| 5 | Peer to Peer | Comunicación directa entre nodos sin intermediarios complejos. |
| 6 | Hello Internet | Salida de una red local hacia infraestructura externa. |
| 7 | Connect the School | Topología aplicada a un entorno escolar con múltiples puntos de acceso. |
| 8 | The Backbone | Enlaces troncales de alta capacidad que interconectan redes principales. |
| 9 | IoT in Agriculture | Conexión de sensores y dispositivos de Internet de las Cosas en campo. |
| 10 | Smart City! | Integración general de infraestructura urbana conectada. |

---

## 3. Arquitectura Técnica

El proyecto está implementado sin frameworks pesados, utilizando únicamente **HTML5, CSS3 y JavaScript (ES6+)** para asegurar compatibilidad en computadoras, tabletas y teléfonos móviles.

### Estructura de archivos principal

- `index.html`: Contenedor principal que carga la interfaz del juego dentro de un `iframe` (`#ne-frame`) e inicializa el gestor global de audio para mantener la música de fondo continua entre pantallas.
- `menu.html` y `levels.html`: Pantalla de inicio y mapa interactivo de selección de niveles. Calcula dinámicamente las coordenadas de los 10 nodos sobre un lienzo SVG responsivo y bloquea o habilita tarjetas según el progreso guardado.
- `level1.html` – `level10.html` / `level1.js` – `level10.js`: Lógica individual de cada tablero. Define una cuadrícula (por ejemplo, 5×4 celdas en los niveles iniciales) con piezas fijas (`fixed`), rotables (`rotate`), espacios vacíos para arrastrar (`slot`) y elementos decorativos (`deco`). La animación de flujo de datos utiliza rutas SVG (`offset-path`) calculadas dinámicamente sobre los centros de las celdas conectadas.
- `src/config.js`: Configuración centralizada con los metadatos, colores de acento, rutas de imágenes y enlaces de los 10 niveles.
- `src/audio.js`: Módulo de sonido basado en **Howler.js** (`v2.2.4`). Gestiona los efectos de clic en botones y piezas, la reproducción en bucle de la música ambiental (`assets/sounds/menu-music.mp3`) y el control de silencio persistente (`ne_audio_muted`).
- `src/win.js`: Controlador de victoria (`NEWin`). Despliega la pantalla de cierre al completar un nivel, actualiza el desbloqueo en `localStorage`, genera partículas de confeti mediante CSS y redirige al siguiente nivel o al menú final.
- `assets/img/`: Recursos visuales e ilustraciones de las tarjetas de nivel generadas mediante herramientas de inteligencia artificial y gráficos vectoriales SVG integrados en el código.

---

## 4. Ejecución Local

Dado que el proyecto utiliza módulos ES (`type="module"` en `levels.html`), debe ejecutarse a través de un servidor HTTP local para evitar restricciones de CORS en el navegador:

1. Clonar o descargar el repositorio:
   ```bash
   git clone <url-del-repositorio>
   cd net-explorers