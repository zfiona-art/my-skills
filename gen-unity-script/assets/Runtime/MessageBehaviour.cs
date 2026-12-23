using UnityEngine;

namespace FrameWork.Message
{
    /// <summary>Listens to Frame messages only while the component is enabled.</summary>
    public abstract class MessageBehaviour : MonoBehaviour
    {
        protected abstract string[] Events { get; }
        protected abstract void Receive(MessageBody message);

        protected virtual void OnEnable()
        {
            foreach (var key in Events)
                MessageManager.Instance.RegisterMessage(key, Receive);
        }

        protected virtual void OnDisable()
        {
            foreach (var key in Events)
                MessageManager.Instance.RemoveMessageListener(key, Receive);
        }
    }
}
