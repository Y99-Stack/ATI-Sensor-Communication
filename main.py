import time
import threading
import numpy as np
import pyqtgraph as pg
from pyqtgraph.Qt import QtCore
from queue import Queue

from ati_mini85 import ATIMini85
from filters import LowPassFilter
from visualization import ForceVisualizer
import keyboard

# configuration
SAMPLING_RATE = 1000   # sampling rate (Hz)
CUTOFF_FREQ = 10.0     # low-pass filter cutoff frequency (Hz)
BUFFER_SIZE = 1000      # data buffer size

def data_acquisition(sensor, data_queue, zero_calibration_event):
    """data acquisition thread: read data from sensor and put into queue"""
    try:
        while True:
            forces = sensor.get_calibrated_forces(num_samples=BUFFER_SIZE)
            if not data_queue.full():
                data_queue.put(forces)
            else:
                print("warning: Data queue is full. Data may be lost.")
            time.sleep(0.01) # read 10ms
            # zero
            if zero_calibration_event.is_set():
                sensor.calibrate_zero()
                print("Zero offset calibrated.")
                zero_calibration_event.clear()
    except KeyboardInterrupt:
        pass

def data_processing(data_queue, filter, visualator):
    """data processing thread: apply filter to the data"""
    try:
        while True:
            if not data_queue.empty():
                forces_batch = data_queue.get()  # get data from queue
                forces_batch = forces_batch.T # [6,1000]
                # 1. filter the forces
                filtered_forces = filter.apply(forces_batch) # [6,1000]
                # TODO: detect force over the safety range
                # 2. extract the latest force data
                lastest_force = filtered_forces[:,-1] # [6, ]
                print(f"Latest force data: {lastest_force}")
                # 3.TODO: apply control algorithm to the data
                # control_signal = controller.update(latest_force, timestamp)
                visualator.update_buffers(filtered_forces.T) # update the visualization
            time.sleep(0.001)
    except KeyboardInterrupt:
        pass

def key_listener(sensor, zero_calibration_event):
    """keyboard listener thread: listen for key press to trigger zero calibration"""
    try:
        print("Press space to calibrate zero offset.")
        while True:
            if keyboard.read_key() == "space":
                zero_calibration_event.set()
    except KeyboardInterrupt: 
        pass

if __name__ == "__main__":
    # initialize sensor
    sensor = ATIMini85()
    sensor.start(sampling_rate=SAMPLING_RATE)
    sensor.calibrate_zero()  # calibrate zero offset

    # initialize low-pass filter
    lp_filter = LowPassFilter(CUTOFF_FREQ, SAMPLING_RATE)
    # TODO: initialize controller
    data_queue = Queue(maxsize=2000) # data queue

    # visualization
    visualator = ForceVisualizer(buffer_size=BUFFER_SIZE, update_interval=100)

    # create an event to signal zero calibration
    zero_calibration_event = threading.Event()

    # start data acquisition and processing threads
    producer = threading.Thread(
        target=data_acquisition,
        args=(sensor, data_queue, zero_calibration_event)
    )
    comsuer = threading.Thread(
        target=data_processing,
        args=(data_queue, lp_filter, visualator)
    )

    listener = threading.Thread(
        target=key_listener,
        args=(sensor, zero_calibration_event)
    )

    producer.start()
    comsuer.start()
    listener.start()

    # visualization
    visualator.run() # run the visualization interface

    # clean up
    sensor.stop()
    producer.join()
    comsuer.join()
    listener.join()

"""
if __name__ == "__main__":
    # initialize sensor
    sensor = ATIMini85()
    sensor.start(sampling_rate=SAMPLING_RATE)
    sensor.calibrate_zero()  # calibrate zero offset

    # initialize low-pass filter
    lp_filter = LowPassFilter(CUTOFF_FREQ, SAMPLING_RATE)

    # initialize data queue
    data_queue = Queue(maxsize=1000)

    # start data acquisition and processing threads
    producer = threading.Thread(
        target=data_acquisition,
        args=(sensor, data_queue)
    )
    consumer = threading.Thread(
        target=data_processing,
        args=(data_queue, lp_filter)
    )

    producer.start()
    consumer.start()

    try:
        while True:
            time.sleep(1)  # main thread sleeps for 1 second
    except KeyboardInterrupt:
        print("\n正在停止采集...")
        sensor.stop()
        producer.join()
        consumer.join()

    app = pg.mkQApp()
    win = pg.GraphicsLayoutWidget(title="ATI mini85 六维力实时监控")
    win.resize(1200, 800)

    # 创建6个子图
    plots = [win.addPlot(row=i, col=0, title=name) for i, name in enumerate(['Fx', 'Fy', 'Fz', 'Mx', 'My', 'Mz'])]
    curves = [p.plot(pen=pg.intColor(i)) for i, p in enumerate(plots)]

    # 初始化数据缓冲区
    buffer_size = 200
    data_buffers = [np.zeros(buffer_size) for _ in range(6)]

    def update():
        # 从DAQ读取数据（假设已集成到全局变量）
        global voltages, processed_forces
        if voltages is not None:
            # 更新缓冲区
            for i in range(6):
                data_buffers[i] = np.roll(data_buffers[i], -len(voltages))
                data_buffers[i][-len(voltages):] = processed_forces[:, i]
                curves[i].setData(data_buffers[i])

    timer = QtCore.QTimer()
    timer.timeout.connect(update)
    timer.start(30)  # 刷新频率约33Hz

    win.show()
    app.exec_()"
    """