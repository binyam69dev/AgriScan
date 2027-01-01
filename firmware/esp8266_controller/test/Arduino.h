#ifndef AGRI_SCAN_ESP8266_HOST_ARDUINO_H
#define AGRI_SCAN_ESP8266_HOST_ARDUINO_H

namespace esp8266_test {
extern unsigned long clockMillis;
}

inline unsigned long millis() { return esp8266_test::clockMillis; }
inline void delay(unsigned long ms) { esp8266_test::clockMillis += ms; }

#endif // AGRI_SCAN_ESP8266_HOST_ARDUINO_H