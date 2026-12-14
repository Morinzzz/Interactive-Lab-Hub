# Interactive Prototyping: The Clock of Pi
**Team:**

Feiyu Zhou
Sirapop Umnakkittikul

Does it feel like time is moving strangely during this semester?

For our first Pi project, we will pay homage to the [timekeeping devices of old](https://en.wikipedia.org/wiki/History_of_timekeeping_devices) by making simple clocks.

It is worth spending a little time thinking about how you mark time, and what would be useful in a clock of your own design.

**Please indicate anyone you collaborated with on this Lab here.**
Be generous in acknowledging their contributions! And also recognizing any other influences (e.g. from YouTube, Github, Twitter) that informed your design. 

## Prep

1. ### Set up your Lab 2 Github

At the start of lab Wednesday, ensure you have the latest lab content by updating your forked repository. 

**📖 [Follow the step-by-step guide for safely updating your fork](pull_updates/README.md)**

This guide covers how to pull updates without overwriting your completed work, handle merge conflicts, and recover if something goes wrong.


2. ### Get Kit and Inventory Parts
Take inventory of the kit parts that you have, and note anything that is missing:

***Update your [parts list inventory](partslist.md)***

3. ### Prepare your Pi for lab this week
[Follow these instructions](prep.md) to download and burn the image for your Raspberry Pi before lab Wednesday.




## Overview
For this assignment, you are going to 

A) [Connect to your Pi](#part-a)  

B) [Try out cli_clock.py](#part-b) 

C) [Set up your RGB display](#part-c)

D) [Try out clock_display_demo](#part-d) 

E) [Modify the code to make the display your own](#part-e)

F) [Make a short video of your modified barebones PiClock](#part-f)

G) [Sketch and brainstorm further interactions and features you would like for your clock for Part 2.](#part-g)

## The Report
This readme.md page in your own repository should be edited to include the work you have done. You can delete everything but the headers and the sections between the \*\*\***stars**\*\*\*. Write the answers to the questions under the starred sentences. Include any material that explains what you did in this lab hub folder, and link it in the readme.

Labs are due on Sunday midnight. Make sure this page is linked to on your main class hub page.

## Part A. 
### Connect to your Pi
Just like you did in the lab prep, ssh on to your pi. Once you get there, create a Python environment (named venv) by typing the following commands.

```
ssh pi@<your Pi's IP address>
...
pi@raspberrypi:~ $ python -m venv venv
pi@raspberrypi:~ $ source venv/bin/activate
(venv) pi@raspberrypi:~ $ 

```

### Setup Personal Access Tokens on GitHub
Set your git name and email so that commits appear under your name.
```
git config --global user.name "Your Name"
git config --global user.email "yourNetID@cornell.edu"
```

The support for password authentication of GitHub was removed on August 13, 2021. That is, in order to link and sync your own lab-hub repo with your Pi, you will have to set up a "Personal Access Tokens" to act as the password for your GitHub account on your Pi when using git command, such as `git clone` and `git push`.
<img width="1020" height="122" alt="image" src="https://github.com/user-attachments/assets/f4515530-14c0-4550-9684-14240db3a96d" />
Following the steps listed [here](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens) from GitHub to set up a token. Depends on your preference, you can set up and select the scopes, or permissions, you would like to grant the token. This token will act as your GitHub password later when you use the terminal on your Pi to sync files with your lab-hub repo.
<img width="1002" height="495" alt="image" src="https://github.com/user-attachments/assets/e9cb339b-fae5-494f-ab6f-0437f5903550" />


## Part B. 
### Try out the Command Line Clock
Clone your own lab-hub repo for this assignment to your Pi and change the directory to Lab 2 folder (remember to replace the following command line with your own GitHub ID):

```
(venv) pi@raspberrypi:~$ git clone https://github.com/<YOURGITID>/Interactive-Lab-Hub.git
(venv) pi@raspberrypi:~$ cd Interactive-Lab-Hub/Lab\ 2/
```
Depends on the setting, you might be asked to provide your GitHub user name and password. Remember to use the "Personal Access Tokens" you just set up as the password instead of your account one!

Check if the directory has clone sucessfully, you should see the Interactive-Lab-Hub under the home directory listed:
```
(venv) pi@raspberrypi:~ $ ls
Bookshelf      Documents            Music     Public                 venv
create_img.sh  Downloads            pi-apps   screen_boot_script.py  Videos
Desktop        Interactive-Lab-Hub  Pictures  Templates
(venv) pi@raspberrypi:~ $
```
<img width="1209" height="285" alt="image" src="https://github.com/user-attachments/assets/a3a7283b-b2a4-4150-99e9-53f006773fe3" />


Install the packages from the requirements.txt and run the example script `cli_clock.py`:

```
(venv) pi@raspberrypi:~/Interactive-Lab-Hub/Lab 2 $ pip install -r requirements.txt
(venv) pi@raspberrypi:~/Interactive-Lab-Hub/Lab 2 $ python cli_clock.py 
02/24/2021 11:20:49
```

The terminal should show the time, you can press `ctrl-c` to exit the script.
If you are unfamiliar with the Python code in `cli_clock.py`, have a look at [this Python refresher](https://hackernoon.com/intermediate-python-refresher-tutorial-project-ideas-and-tips-i28s320p). If you are still concerned, please reach out to the teaching staff!
<img width="1188" height="125" alt="image" src="https://github.com/user-attachments/assets/7d612453-b676-4101-a5c1-987da53aa8fd" />


## Part C. 
### Set up your RGB Display
We have asked you to equip the [Adafruit MiniPiTFT](https://www.adafruit.com/product/4393) on your Pi in the Lab 2 prep already. Here, we will introduce you to the MiniPiTFT and Python scripts on the Pi with more details.

<img src="https://cdn-learn.adafruit.com/assets/assets/000/082/842/large1024/adafruit_products_4393_iso_ORIG_2019_10.jpg" height="200" />

The Raspberry Pi 5 has a variety of interfacing options. When you plug the pi in the red power LED turns on. Any time the SD card is accessed the green LED flashes. It has standard USB ports and HDMI ports. Less familiar it has a set of 20x2 pin headers that allow you to connect a various peripherals.

<img src="https://maker.pro/storage/g9KLAxU/g9KLAxUiJb9e4Zp1xcxrMhbCDyc3QWPdSunYAoew.png" height="400" />

To learn more about any individual pin and what it is for go to [pinout.xyz](https://pinout.xyz/pinout/3v3_power) and click on the pin. Some terms may be unfamiliar but we will go over the relevant ones as they come up.

### Hardware (you have already done this in the prep)

From your kit take out the display and the [Raspberry Pi 5](https://www.google.com/url?sa=i&url=https%3A%2F%2Fwww.raspberrypi.com%2Fproducts%2Fraspberry-pi-5%2F&psig=AOvVaw330s4wIQWfHou2Vk3-0jUN&ust=1757611779758000&source=images&cd=vfe&opi=89978449&ved=0CBMQjRxqFwoTCPi1-5_czo8DFQAAAAAdAAAAABAE)

Line up the screen and press it on the headers. The hole in the screen should match up with the hole on the raspberry pi.

<p float="left">
<img src="https://cdn-learn.adafruit.com/assets/assets/000/087/539/medium640/adafruit_products_4393_quarter_ORIG_2019_10.jpg?1579991932" height="200" />
<img src="https://cdn-learn.adafruit.com/assets/assets/000/082/861/original/adafruit_products_image.png" height="200">
</p>

### Testing your Screen

The display uses a communication protocol called [SPI](https://www.circuitbasics.com/basics-of-the-spi-communication-protocol/) to speak with the raspberry pi. We won't go in depth in this course over how SPI works. The port on the bottom of the display connects to the SDA and SCL pins used for the I2C communication protocol which we will cover later. GPIO (General Purpose Input/Output) pins 23 and 24 are connected to the two buttons on the left. GPIO 22 controls the display backlight.

To show you the IP and Mac address of the Pi to allow connecting remotely we created a service that launches a python script that runs on boot. For the following steps stop the service by typing ``` sudo systemctl stop piscreen.service --now```. Othwerise two scripts will try to use the screen at once. You may start it again by typing ``` sudo systemctl start piscreen.service --now```
<img width="2275" height="1280" alt="0bd0443558aa54637f7f0af1b47b7e38" src="https://github.com/user-attachments/assets/7f127a01-6425-4836-9f25-9ad25bc3907e" />

We can test it by typing 
```
(venv) pi@raspberrypi:~/Interactive-Lab-Hub/Lab 2 $ python screen_test.py
```
<img width="999" height="108" alt="image" src="https://github.com/user-attachments/assets/f8aaeab7-721f-4b09-af6a-43cb4bd0a51f" />
<img width="2275" height="1280" alt="c393f1c617eecdd5404729ee444d7f97" src="https://github.com/user-attachments/assets/feec41a7-a8b3-42e9-887f-51da85aef057" />
<img width="2275" height="1280" alt="0f8dde13236689d257e96e9b227c6ccb" src="https://github.com/user-attachments/assets/b5278128-2f2f-4407-8f59-c888350dee0d" />
<img width="2275" height="1280" alt="4ccb1eb79082aae13fbe3fe13a89594d" src="https://github.com/user-attachments/assets/9a57a8b3-c189-4be6-9b49-5cd3e46c5c14" />

You can type the name of a color then press either of the buttons on the MiniPiTFT to see what happens on the display! You can press `ctrl-c` to exit the script. Take a look at the code with
```
(venv) pi@raspberrypi:~/Interactive-Lab-Hub/Lab 2 $ cat screen_test.py
```

#### Displaying Info with Texts
You can look in `screen_boot_script.py` for how to display text on the screen!

#### Displaying an image

You can look in `image.py` for an example of how to display an image on the screen. Can you make it switch to another image when you push one of the buttons?



## Part D. 
### Set up the Display Clock Demo
Work on `screen_clock.py`, try to show the time by filling in the while loop (at the bottom of the script where we noted "TODO" for you). You can use the code in `cli_clock.py` and `stats.py` to figure this out.

### How to Edit Scripts on Pi
Option 1. One of the ways for you to edit scripts on Pi through terminal is using [`nano`](https://linuxize.com/post/how-to-use-nano-text-editor/) command. You can go into the `screen_clock.py` by typing the follow command line:
```
(venv) pi@raspberrypi:~/Interactive-Lab-Hub/Lab 2 $ nano screen_clock.py
```
You can make changes to the script this way, remember to save the changes by pressing `ctrl-o` and press enter again. You can press `ctrl-x` to exit the nano mode. There are more options listed down in the terminal you can use in nano.

Option 2. Another way for you to edit scripts is to use VNC on your laptop to remotely connect your Pi. Try to open the files directly like what you will do with your laptop and edit them. Since the default OS we have for you does not come up a python programmer, you will have to install one yourself otherwise you will have to edit the codes with text editor. [Thonny IDE](https://thonny.org/) is a good option for you to install, try run the following command lines in your Pi's ternimal:

  ```
  pi@raspberrypi:~ $ sudo apt install thonny
  pi@raspberrypi:~ $ sudo apt update && sudo apt upgrade -y
  ```

Now you should be able to edit python scripts with Thonny on your Pi.

Option 3. A nowadays often preferred method is to use Microsoft [VS code to remote connect to the Pi](https://www.raspberrypi.com/news/coding-on-raspberry-pi-remotely-with-visual-studio-code/). This gives you access to a fullly equipped and responsive code editor with terminal and file browser.  

Pro Tip: Using tools like [code-server](https://coder.com/docs/code-server/latest) you can even setup a VS Code coding environment hosted on your raspberry pi and code through a web browser on your tablet or smartphone! 
<img width="2275" height="1280" alt="a056bf564283ba768cf3e574b20bb7db" src="https://github.com/user-attachments/assets/1bcf3803-12e1-4812-83e5-e2ef1edef893" />

## Part E. Read Part 2. Sketch and brainstorm further interactions and features you would like for your clock.

One potential source of ideas might be thinking about other clocks and timekeeping devices for inspiration.

Another might be novel units of time. How do you measure a year? [In daylights? In midnights? In cups of coffee?](https://www.youtube.com/watch?v=wsj15wPpjLY)

We strongly discourage literal digital or analog clock display: Be creative.
<img width="1596" height="1079" alt="4e0680ce17ce036ef14b1f00c3198724" src="https://github.com/user-attachments/assets/5659e3c3-bd13-479e-a78a-7898fa472c3c" />
September is an egg that gradually hatches and grows each month as time passes, graduating in June.
The background changes with the real-world cycle of day and night; late at night, the character automatically changes into pajamas.
A little chick moves at a constant speed along the bottom of the screen. It walks to the right for 30 seconds, then to the left for 30 seconds; one complete round trip represents one minute that has passed.
Focus Mode (Button A): Press once to start a 30-minute Pomodoro timer; the chick puts on glasses and reads. Press again to exit.
Check Time (Button B): Press and hold to display the time in large digits; release to return to the main screen.


** Insert ideas, sketches, [Verplank diagrams](https://ccrma.stanford.edu/courses/250a-fall-2004/IDSketchbok.pdf)), storyboards for your ideas **

<img width="1271" height="1018" alt="image" src="https://github.com/user-attachments/assets/49e66d96-d7bc-4e08-b398-39dc9207f44a" />

I-Clock is more than just a clock that tells the time out loud. It has its own personality, which changes throughout the day. In the morning, it might sound energetic and cheerful, while late at night, it becomes drowsy, slow, and ready for bed.

When the A button is pressed, I-Clock announces the current time and follows it with a short message that matches the time of day. These messages vary so that the clock does not repeat the same response every time. For example, early in the morning it might say something like, “Good morning!” in a bright, upbeat voice, while late at night it may sound sleepy and ready to go to bed.

The B button can be used to repeat the most recent time and message. Pressing the A and B buttons together allows the user to switch between different moods and personalities.


**Put the names of the people you gave feedback to here. (Even better, add links to their repos here!)**  
Collaborators: Manrong Mao(mm3599), Wenqing Pan(wp273)  
https://github.com/manrongm/Interactive-Lab-Hub/tree/mm3599-lab2a/Lab%202  
I liked how your clock idea gives time a visual personality instead of only showing numbers. The egg and chick concept makes the passage of time feel more playful, especially because the chick moves back and forth to represent each minute. I also think the day-and-night background and pajama change make the clock feel connected to the user’s daily routine. The Focus Mode is also useful because the same device can become a Pomodoro timer when the user presses Button A. The I-Clock idea adds another interesting layer because the clock changes its voice and mood depending on the time of day. One thing I would still like to know is how the different visual and voice features will work together without making the screen or interaction feel too busy.

Feedback from https://github.com/Youssef-Chip/Interactive-Lab-Hub/blob/Fall2026/Lab%202/README.md:

I think the “Egg” is a very creative way to make a clock that measures a year and I really like the story that you gave to your character. However I do think if it weren’t for the text below your storyboard, I would’ve been a bit confused about how you were gonna make the clock measure a year. Additionally, I really love the Pomodoro timer option that you introduced, I think it’s a very useful feature that I would definitely use.

I think your storyboard for your second clock idea is much clearer and I was able to understand how the clock works. My only feedback is that I would prefer to use your first clock just because the idea that the clock can speak might creep me out sometimes.

Feedback from https://github.com/Afrozaktar/Interactive-Lab-Hub/tree/Fall2026/Lab%202:

I actually really like the egg idea, especially the part where you can set a 30-minute timer and the chicken puts on the glasses. I think it is a really nice way to force you to study and stay focused.I was a little confused by the first storyboard at first. I could see that there were a lot of cool features, but I wasn’t exactly sure what each feature was supposed to do until I read the storyboard description below. I think the second storyboard is much clearer because I understood the interaction right away, and from the demo, it worked exactly as the storyboard described. The only thing I would change is the random quote on the clock. I think it would be more interesting if the message were related to the time of day. For example, in the morning it could say something like “Time for breakfast!” rather than showing a random quote. That could make the clock feel more connected to the user’s daily routine.

# Lab 2 Part 2

## Prep 

1. Pick up remaining parts for kit on Wednesday lab class. Check the updated [parts list inventory](partslist.md) and let the TA know if there is any part missing.

2. Look at and give feedback on the Part E. for at least 3 other people in the class and get 3 people to comment on your Part E!)
**Put the feedback for your ideas here.**

## Update your Lab Hub

[Update your Lab Hub](pull_updates/README.md) to get the latest content and requirements for Part 2.

## Modify the barebones clock to make it your own

Start small, pick just one element of your overall idea, just to show you have a handle on the code and components.

\*\*\***Put a copy of your code in your Lab 2 Github repo.**\*\*\*

## Make a short video of your modified barebones PiClock

\*\*\***Take a video of your barely modified PiClock.**\*\*\*

Link to my version of barely modified PiClock: https://drive.google.com/file/d/1NXdWF6a8x4kc7Tw7Xygdhdo_b5ww3H2q/view?usp=sharing

After you edit and work on the scripts for Lab 2, the files should be upload back to your own GitHub repo! You can push to your personal github repo by adding the files here, commiting and pushing.

```
(venv) pi@raspberrypi:~/Interactive-Lab-Hub/Lab 2 $ git add .
(venv) pi@raspberrypi:~/Interactive-Lab-Hub/Lab 2 $ git commit -m 'your commit message here'
(venv) pi@raspberrypi:~/Interactive-Lab-Hub/Lab 2 $ git push
```

After that, Git will ask you to login to your GitHub account to push the updates online, you will be asked to provide your GitHub user name and password. Remember to use the "Personal Access Tokens" you set up in Part A as the password instead of your account one! Go on your GitHub repo with your laptop, you should be able to see the updated files from your Pi!

## Now, make your own PiClock

Do take advantage of having done the previous iteration to refine and simplify your design.

** Insert any updates ideas, sketches, [Verplank diagrams](https://ccrma.stanford.edu/courses/250a-fall-2004/IDSketchbok.pdf))!, storyboards for your ideas **


\*\*\***Put a copy of your code in your Lab 2 Github repo.**\*\*\*

\*\*\***Take a video of your PiClock.**\*\*\*

Video of my finished PiClock: https://drive.google.com/file/d/1DdapGa5ptk78G6kTJc_Fss_N8z1Q0pIL/view?usp=sharing

Code: [`iclock/`](iclock/)

I-Clock is more than a simple talking clock. In addition to announcing the current time, it has its own personality that changes depending on the time of day. In the morning, it may sound cheerful and energetic, while late at night, its voice becomes slower, sleepier, and more ready for bed.

When the A button is pressed, I-Clock announces the current time and then gives a short message that matches that specific time of day. After receiving feedback, I improved this feature by using a free LLM API to generate messages that are more relevant to the current time. Instead of relying on a small set of pre-written responses, the clock can now generate a new message each time the button is pressed. This makes the interactions feel more natural and helps prevent the responses from becoming repetitive. For example, in the early morning, I-Clock might give an upbeat greeting to help start the day, while late at night, it may respond with a more relaxed or sleepy message.

The B button allows the user to repeat the most recent time announcement and message. Pressing the A and B buttons at the same time lets the user switch between different moods and personalities, giving I-Clock an additional level of customization and interaction.

The idea is entirely my own, but LLM is used to help with the implementation of the clock and debugging.  

Video of Chick Clock: https://drive.google.com/file/d/1gunFrKUVHmzoLiF5AXv3eXD-Hc31A1sf/view?usp=drivesdk  

Code: [`chick_clock/`](chick_clock/)

Instead of only showing the time, Chick Clock turns the day and the school year into a small chick on the screen. The chick walks one full trip across the grass every minute, the sky changes with the hour, and the chick itself grows from an egg at the start of the year into later stages as the months pass. Late at night it looks sleepy; during the day it is awake and moving.  

When the A button is pressed, the chick starts a 30-minute focus timer. It puts on glasses, sits with a book, and a countdown appears on the screen. Pressing A again stops the timer. After receiving feedback that the time mapping was hard to read, I made the clock itself clearer: the chick still walks the minute, a short chirp marks each new minute, and on the hour the clock strikes. Eight in the morning and eight at night both ring eight times, and the screen shows the time as 8:00 AM or 8:00 PM so the hour is easy to tell apart.  

A short press on B asks for the current hour the same way. Holding B shows the exact time, the date, and how far the school year has come. Pressing A and B at the same time steps through a preview of the day and each growth stage, so the different times and months can be shown without waiting for them to happen.  


Disclaimer: I used ChatGPT to look up the design capability of Raspberry Pi. And Cursor for the project development. And I guarantee my design is based on my original ideas.
<img width="1646" height="956" alt="image" src="https://github.com/user-attachments/assets/4c1b1e00-dd12-4955-993b-99b93a5e7205" />


You are permitted (but not required) to work in groups and share a turn in; you are expected to make equal contribution on any group work you do, and N people's group project should look like N times the work of a single person's lab.  Make sure the page for the group turn in is linked to your personal Interactive Lab Hub page. 


