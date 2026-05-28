/*
 * gesture_robot.ino
 * Робот с управлением жестами
 * Команды: F, B, L, R, S, U, D
 */

// Пины для драйвера двигателей L298N
#define ENA 5    // ШИМ левого мотора
#define IN1 7    
#define IN2 8    
#define ENB 6    // ШИМ правого мотора
#define IN3 9    
#define IN4 10

// Пины индикации
#define LED_GREEN 12
#define LED_BLUE 11
#define LED_RED 13
#define BTN_STOP 2

// Константы
#define MAX_SPEED 200
#define MIN_SPEED 100
#define TIMEOUT_MS 500

int currentSpeed = 150;
unsigned long lastCmdTime = 0;
bool emergencyStop = false;

void setup() {
  pinMode(ENA, OUTPUT);
  pinMode(IN1, OUTPUT);
  pinMode(IN2, OUTPUT);
  pinMode(ENB, OUTPUT);
  pinMode(IN3, OUTPUT);
  pinMode(IN4, OUTPUT);
  pinMode(LED_GREEN, OUTPUT);
  pinMode(LED_BLUE, OUTPUT);
  pinMode(LED_RED, OUTPUT);
  pinMode(BTN_STOP, INPUT_PULLUP);
  
  Serial.begin(9600);
  stopMotors();
  
  digitalWrite(LED_GREEN, HIGH);
  delay(500);
  digitalWrite(LED_GREEN, LOW);
  digitalWrite(LED_BLUE, HIGH);
  delay(500);
  digitalWrite(LED_BLUE, LOW);
  digitalWrite(LED_GREEN, HIGH);
}

void loop() {
  // Аварийная кнопка
  if (digitalRead(BTN_STOP) == LOW) {
    emergencyStop = true;
    stopMotors();
    digitalWrite(LED_RED, HIGH);
    digitalWrite(LED_GREEN, LOW);
    delay(100);
    return;
  }
  
  // Чтение команд
  if (Serial.available() > 0) {
    char cmd = Serial.read();
    lastCmdTime = millis();
    digitalWrite(LED_BLUE, HIGH);
    delay(50);
    digitalWrite(LED_BLUE, LOW);
    
    switch(cmd) {
      case 'F': moveForward(currentSpeed); break;
      case 'B': moveBackward(currentSpeed); break;
      case 'L': turnLeft(currentSpeed); break;
      case 'R': turnRight(currentSpeed); break;
      case 'S': stopMotors(); break;
      case 'U': if (currentSpeed < MAX_SPEED) currentSpeed += 10; break;
      case 'D': if (currentSpeed > MIN_SPEED) currentSpeed -= 10; break;
    }
  }
  
  // Таймаут
  if (millis() - lastCmdTime > TIMEOUT_MS) {
    stopMotors();
  }
  
  delay(20);
}

void moveForward(int spd) {
  digitalWrite(IN1, HIGH); digitalWrite(IN2, LOW);
  analogWrite(ENA, spd);
  digitalWrite(IN3, HIGH); digitalWrite(IN4, LOW);
  analogWrite(ENB, spd);
}

void moveBackward(int spd) {
  digitalWrite(IN1, LOW); digitalWrite(IN2, HIGH);
  analogWrite(ENA, spd);
  digitalWrite(IN3, LOW); digitalWrite(IN4, HIGH);
  analogWrite(ENB, spd);
}

void turnLeft(int spd) {
  digitalWrite(IN1, LOW); digitalWrite(IN2, HIGH);
  analogWrite(ENA, spd);
  digitalWrite(IN3, HIGH); digitalWrite(IN4, LOW);
  analogWrite(ENB, spd);
}

void turnRight(int spd) {
  digitalWrite(IN1, HIGH); digitalWrite(IN2, LOW);
  analogWrite(ENA, spd);
  digitalWrite(IN3, LOW); digitalWrite(IN4, HIGH);
  analogWrite(ENB, spd);
}

void stopMotors() {
  analogWrite(ENA, 0);
  analogWrite(ENB, 0);
  digitalWrite(IN1, LOW); digitalWrite(IN2, LOW);
  digitalWrite(IN3, LOW); digitalWrite(IN4, LOW);
}