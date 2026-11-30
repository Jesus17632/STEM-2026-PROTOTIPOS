# AutoModelCar — Navegación Autónoma, Visión por Computadora y Simulación en TORCS

Este repositorio agrupa los módulos desarrollados para navegación autónoma, percepción y simulación vehicular en el proyecto **AutoModelCar**. El trabajo abarca desde la validación inicial en **Gazebo** y **ROS 2** con visión clásica, hasta la detección de señales de alto con **YOLOv8** y el entrenamiento de un agente de conducción autónoma en **TORCS** con **PyTorch**.

---

## 1. Estructura del Repositorio

```text
├── project-automodelcar-v1-main/    # Simulación en Gazebo, pista JPG y seguimiento de carril en ROS 2
├── project-yolo-stop-sign-main/     # Detector YOLOv8 entrenado con 10k imágenes (Roboflow) para señales de alto
└── project-torcs-training-main/     # Entrenamiento y control autónomo en TORCS con PyTorch
```

---

## 2. Simulación en Gazebo y Visión Clásica (`project-automodelcar-v1-main`)

Primera etapa enfocada en validar el movimiento del vehículo y el seguimiento de carril dentro de un entorno simulado controlado antes de pasar a redes neuronales.

### Entorno y ROS 2
- **Pista desde imagen JPG:** Se cargó una imagen `.jpg` directamente como textura de pista dentro de un mundo de Gazebo para probar trazados, curvas y carriles sin modelar geometrías 3D complejas.
- **Nodos ROS 2:** Suscripción a los tópicos de cámara del vehículo simulado y publicación de comandos de dirección y velocidad.

### Pipeline de Visión Clásica
1. **Región de Interés (ROI):** Recorte de la sección inferior de la imagen para enfocarse únicamente en la pista y descartar el fondo.
2. **Filtro de Canny:** Conversión a escala de grises, suavizado gaussiano para reducir ruido y extracción de bordes.
3. **Transformada de Hough:** Detección probabilística de segmentos de recta (`HoughLinesP`) para identificar las líneas izquierda y derecha del carril.
4. **Control de Carril:** Cálculo del error lateral respecto al centro del carril para corregir el ángulo de dirección.

---

## 3. Detección de Señales de Alto con YOLOv8 (`project-yolo-stop-sign-main`)

Módulo de percepción basado en aprendizaje profundo para identificar señales de alto (`Stop Sign`) en tiempo real.

- **Dataset:** Conjunto de **10,000 imágenes** etiquetadas y preparadas en **Roboflow**, incluyendo variaciones de escala, iluminación y perspectiva.
- **Modelo:** **YOLOv8** entrenado para detectar la señal de alto y estimar su proximidad mediante el tamaño de la caja delimitadora (*bounding box*) en escena.

---

## 4. Conducción Autónoma en TORCS (`project-torcs-training-main`)

Etapa más compleja del proyecto, enfocada en entrenar y probar un agente de conducción autónoma dentro del simulador de carreras **TORCS** (*The Open Racing Car Simulator*) utilizando **PyTorch**.

### Arquitectura y Funcionamiento
- **Conexión Simulador–Agente:** Comunicación en tiempo real entre TORCS y los scripts en Python para leer el estado del vehículo (posición lateral en pista, ángulo respecto al eje, velocidad y sensores de distancia) e imagen de cámara.
- **Modelo Neuronal (PyTorch):** Red neuronal entrenada mediante aprendizaje por imitación (*Behavioral Cloning*) a partir de recorridos de referencia en pista.
- **Salidas Continuas:** Predicción simultánea de tres comandos normalizados para controlar el vehículo:
  - `steer`: Dirección $[-1, 1]$.
  - `accel`: Aceleración $[0, 1]$.
  - `brake`: Frenado $[0, 1]$.
- **Evaluación en Circuito:** Pruebas de conducción continua en pista, ajustando el entrenamiento para evitar desviaciones acumuladas en curvas cerradas y recuperar la trayectoria ante salidas parciales del carril.

---

## 5. Requisitos e Instalación

- **Sistema Operativo:** Ubuntu Linux con **ROS 2**, **Gazebo** y **TORCS** instalados.
- **Python 3.10+:**

```bash
pip install torch torchvision opencv-python numpy ultralytics matplotlib
```

---

## 6. Ejecución por Módulo

### 1. Gazebo + Visión Clásica (ROS 2)
```bash
cd project-automodelcar-v1-main
colcon build
source install/setup.bash
ros2 launch automodelcar_sim track_world.launch.py
ros2 run automodelcar_vision lane_follower_node
```

### 2. Detección de Señales de Alto (YOLOv8)
```bash
cd project-yolo-stop-sign-main
python3 detect_stop.py --weights best.pt --source 0
```

### 3. Entrenamiento y Prueba en TORCS
```bash
cd project-torcs-training-main
python3 train.py --data dataset_torcs/ --epochs 50
python3 drive_torcs.py --model checkpoints/model_best.pth
```