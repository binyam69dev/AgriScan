#ifndef AGRI_SCAN_ESP8266_MOTOR_CONFIG_H
#define AGRI_SCAN_ESP8266_MOTOR_CONFIG_H

/// Logical motor-driver connections. These are deliberately unassigned until
/// the exact ESP-12E breakout and driver wiring have been confirmed.
///
/// Supply values as build flags only after validating the physical board and
/// driver. Values are chip GPIO numbers, not board labels such as D1/D2.
/// A value of -1 is unassigned and prevents motor initialization.
#ifndef AGRI_LEFT_FORWARD_GPIO
#define AGRI_LEFT_FORWARD_GPIO -1
#endif
#ifndef AGRI_LEFT_BACKWARD_GPIO
#define AGRI_LEFT_BACKWARD_GPIO -1
#endif
#ifndef AGRI_LEFT_PWM_GPIO
#define AGRI_LEFT_PWM_GPIO -1
#endif
#ifndef AGRI_RIGHT_FORWARD_GPIO
#define AGRI_RIGHT_FORWARD_GPIO -1
#endif
#ifndef AGRI_RIGHT_BACKWARD_GPIO
#define AGRI_RIGHT_BACKWARD_GPIO -1
#endif
#ifndef AGRI_RIGHT_PWM_GPIO
#define AGRI_RIGHT_PWM_GPIO -1
#endif

#ifndef AGRISCAN_WIFI_SSID
#define AGRISCAN_WIFI_SSID ""
#endif
#ifndef AGRISCAN_WIFI_PASSWORD
#define AGRISCAN_WIFI_PASSWORD ""
#endif

#endif // AGRI_SCAN_ESP8266_MOTOR_CONFIG_H