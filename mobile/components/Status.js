import React from 'react';
import { View, Text, StyleSheet } from 'react-native';

const Status = ({ status }) => {
  const isRunning = status === 'running';
  const statusStyle = isRunning ? styles.running : styles.stopped;
  const statusText = isRunning ? 'Running' : 'Stopped';

  return (
    <View style={[styles.container, statusStyle]}>
      <Text style={styles.text}>{statusText}</Text>
    </View>
  );
};

const styles = StyleSheet.create({
  container: {
    paddingVertical: 10,
    borderRadius: 8,
    alignItems: 'center',
    justifyContent: 'center',
    marginVertical: 10,
  },
  running: {
    backgroundColor: '#28a745',
  },
  stopped: {
    backgroundColor: '#dc3545',
  },
  text: {
    color: '#fff',
    fontWeight: 'bold',
    fontSize: 18,
    textTransform: 'uppercase',
  },
});

export default Status;
